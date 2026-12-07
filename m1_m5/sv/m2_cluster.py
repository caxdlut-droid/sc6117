"""M2-B: embedding + hierarchical (or HDBSCAN) clustering -> LLM names each cluster and
flags outliers (workflow 4.2). The LLM cannot add or delete members: outlier ids that
are not in the cluster are ignored, and flagged outliers are moved to their own
single-item clusters so every source is kept.

Second pass (merge): each cluster with >= merge_knn_min_size members is compared with
its merge_knn_k nearest such clusters by centroid embedding (mean of the members'
pain_summary vectors). Up to merge_rounds rounds: neighbours are recomputed from the
merged groups after each round. The judge always sees each group's ANCHOR, i.e. its
representative cluster's original canonical_pain and original quotes; the LLM's
merged_canonical_pain is only the display name used in outputs and the report. The LLM sees canonical statement + up to 3 verbatim quotes per
side; only pairs it confirms as the same root problem are merged, and the merged
cluster takes the LLM's merged_canonical_pain (checked in code: <= 25 words). Every
decision, with the LLM's reason and confidence, is appended to the merge_log table.
Decisions are always made between the two groups' representative (largest) clusters,
so merges cannot chain through intermediate clusters."""
from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import numpy as np

from .config import Settings
from .db import Database
from .embed import Embedder, l2_normalize
from .llm import LLM, StructureError
from .m2_extract import accepted_items
from .prompts import M2_CLUSTER_SYSTEM, M2_MERGE_SYSTEM
from .schemas import ClusterLabel, MergeDecision

log = logging.getLogger(__name__)


def cluster_embeddings(emb: np.ndarray, method: str = "hdbscan", min_cluster_size: int = 2,
                       agglo_distance: float = 0.35) -> np.ndarray:
    """Returns one label per row; -1 means noise (becomes a single-item cluster)."""
    n = len(emb)
    if n == 0:
        return np.array([], dtype=int)
    if n == 1:
        return np.array([0])
    x = l2_normalize(emb)
    if method == "hdbscan" and n > min_cluster_size:
        from sklearn.cluster import HDBSCAN
        # Euclidean distance on unit vectors is monotonic in cosine distance.
        return HDBSCAN(min_cluster_size=min_cluster_size, metric="euclidean",
                       copy=True).fit_predict(x)
    from sklearn.cluster import AgglomerativeClustering
    return AgglomerativeClustering(n_clusters=None, metric="cosine", linkage="average",
                                   distance_threshold=agglo_distance).fit_predict(x)


def group_labels(labels: np.ndarray) -> list[list[int]]:
    """Index groups; noise points (-1) each become their own group. Largest groups first."""
    groups: dict[int, list[int]] = {}
    singles = []
    for i, lab in enumerate(labels.tolist()):
        if lab == -1:
            singles.append([i])
        else:
            groups.setdefault(lab, []).append(i)
    return sorted(groups.values(), key=lambda g: (-len(g), g[0])) + singles


def accept_outliers(outlier_ids: list[str], ids: list[str], shown: list[str]) -> tuple[list[str], str]:
    """Code check on the label's outlier list. Ids not in the cluster are ignored (no
    invented ids). The label must name the MAJORITY problem, so outliers must be fewer
    than half of the items the LLM was shown; otherwise the split is rejected and the
    cluster is kept whole (with a note), never emptied."""
    shown_set = set(shown)
    out = [o for o in dict.fromkeys(outlier_ids) if o in ids and o in shown_set]
    if out and 2 * len(out) >= len(shown):
        return [], f"outlier list rejected: {len(out)} of {len(shown)} shown items flagged (not a minority)"
    return out, ""


def run_clustering(llm: LLM, embedder: Embedder, db: Database, s: Settings) -> dict:
    items = accepted_items(db)
    if not items:
        raise SystemExit("No accepted pain items. Run collect + extract first.")
    summaries = [it["extraction"]["pain_summary"] for it in items]
    emb = embedder.embed(summaries)
    labels = cluster_embeddings(emb, s.cluster_method, s.min_cluster_size, s.agglo_distance)
    groups = group_labels(labels)

    def shown_of(idx: list[int]) -> list[int]:
        # Large clusters: show the LLM only the items closest to the centroid, so the
        # answer (and any outlier list) stays short. Outliers can only come from that sample.
        if len(idx) <= s.label_sample:
            return idx
        centroid = emb[idx].mean(axis=0)
        return [idx[j] for j in np.argsort(-(emb[idx] @ centroid))[:s.label_sample]]

    def label(idx: list[int]):
        listing = "\n".join(f"[{items[i]['item_id']}] {summaries[i]}" for i in shown_of(idx))
        try:
            return llm.json(ClusterLabel, M2_CLUSTER_SYSTEM, listing, purpose="m2_cluster")
        except StructureError as e:
            log.warning("cluster label failed, kept unlabeled: %s", e)
            return None

    # One naming call per multi-item cluster, in parallel (they are independent); order is kept.
    multi = [idx for idx in groups if len(idx) > 1]
    with ThreadPoolExecutor(max_workers=max(1, s.workers)) as ex:
        named = dict(zip(map(tuple, multi), ex.map(label, multi)))
    final: list[dict] = []
    for idx in groups:
        ids = [items[i]["item_id"] for i in idx]
        if len(idx) == 1:
            final.append({"members": ids, "outliers": [], "canonical": summaries[idx[0]],
                          "reason": "single item", "method": f"{s.cluster_method}:single"})
            continue
        lab = named[tuple(idx)]
        if lab is None:
            final.append({"members": ids, "outliers": [], "canonical": summaries[idx[0]],
                          "reason": "label failed: needs manual review", "method": s.cluster_method})
            continue
        outliers, note = accept_outliers(lab.outlier_ids, ids, [items[i]["item_id"] for i in shown_of(idx)])
        members = [i for i in ids if i not in outliers]
        final.append({"members": members, "outliers": outliers, "canonical": lab.canonical_pain,
                      "reason": lab.reason + (f" | {note}" if note else ""), "method": s.cluster_method})
        for o in outliers:   # keep every source: outliers become their own clusters
            j = ids.index(o)
            final.append({"members": [o], "outliers": [], "canonical": summaries[idx[j]],
                          "reason": "flagged as outlier of another cluster",
                          "method": f"{s.cluster_method}:outlier"})
    quotes = [it["extraction"]["quote"] for it in items]
    final, decisions = merge_duplicates(llm, s, final, quotes,
                                        {it["item_id"]: k for k, it in enumerate(items)}, emb)
    final.sort(key=lambda c: -len(c["members"]))
    log_merges(db, decisions)
    db.execute("DELETE FROM clusters")
    for n, c in enumerate(final, 1):
        db.execute("INSERT INTO clusters(cluster_id, canonical_pain, member_ids, outlier_ids, reason, method) "
                   "VALUES (?,?,?,?,?,?)",
                   (f"C{n:03d}", c["canonical"], json.dumps(c["members"]), json.dumps(c["outliers"]),
                    c["reason"], c["method"]))
    multi = sum(len(c["members"]) > 1 for c in final)
    return {"items": len(items), "clusters": len(final), "multi_item_clusters": multi,
            "outliers_moved": sum(len(c["outliers"]) for c in final),
            "merge_pairs_checked": len(decisions),
            "merge_rounds_run": max((d["round"] for d in decisions), default=0),
            "merges_confirmed": sum(d["same_problem"] for d in decisions)}


def log_merges(db: Database, decisions: list[dict]) -> str:
    """Append every merge decision of this run to merge_log (kept across runs for audit)."""
    run_at = datetime.now(timezone.utc).isoformat()
    for d in decisions:
        db.execute("INSERT INTO merge_log(run_at, round, a, b, a_size, b_size, centroid_similarity, "
                   "is_same_problem, merged_canonical_pain, reason, confidence, note) "
                   "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                   (run_at, d.get("round", 1), d["a"], d["b"], d["a_size"], d["b_size"], d["centroid_similarity"],
                    int(d["same_problem"]), d["merged_canonical_pain"], d["reason"],
                    d["confidence"], d["note"]))
    return run_at


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a: int, b: int) -> None:
        self.parent[self.find(b)] = self.find(a)


def cluster_centroids(clusters: list[dict], item_emb: np.ndarray, pos: dict[str, int]) -> np.ndarray:
    """Unit-length mean of the members' pain_summary embeddings, one row per cluster."""
    return l2_normalize(np.vstack([item_emb[[pos[m] for m in c["members"]]].mean(axis=0)
                                   for c in clusters]))


def merge_candidates(centroids: np.ndarray, sizes: list[int], k: int = 3, min_size: int = 2,
                     max_pairs: int = 400) -> list[tuple[int, int, float]]:
    """Centroid top-k nearest neighbours: among clusters with >= min_size members, each
    cluster is paired with its k most similar such clusters (by centroid cosine).
    Returns unique pairs (i, j, sim), most similar first."""
    if k <= 0:
        return []
    sim = centroids @ centroids.T
    pool = [i for i in range(len(sizes)) if sizes[i] >= min_size]
    pairs: set[tuple[int, int]] = set()
    for a in pool:
        for b in sorted((b for b in pool if b != a), key=lambda b: (-sim[a, b], b))[:k]:
            pairs.add((min(a, b), max(a, b)))
    out = [(i, j, float(sim[i, j])) for i, j in pairs]
    return sorted(out, key=lambda p: (-p[2], p[0], p[1]))[:max_pairs]


MAX_MERGED_WORDS = 25


def _describe(label: str, name: str, members: list[str], quotes: list[str], pos: dict[str, int],
              k: int = 3) -> str:
    lines = "\n".join(f'- "{quotes[pos[m]][:300]}"' for m in members[:k])
    return f"Cluster {label}\nCanonical problem: {name}\nUser quotes (verbatim):\n{lines}"


def merged_name(d: MergeDecision, fallback: str) -> tuple[str, str]:
    """Rule 4 of the merge prompt, enforced in code: a merged name is used only when the
    clusters are the same problem and the name is non-empty and at most 25 words."""
    name = " ".join(d.merged_canonical_pain.split())
    if not d.is_same_problem:
        return fallback, ""
    if not name:
        return fallback, "empty merged name: kept the larger cluster's name"
    if len(name.split()) > MAX_MERGED_WORDS:
        return fallback, f"merged name over {MAX_MERGED_WORDS} words: kept the larger cluster's name"
    return name, ""


def merge_duplicates(llm: LLM, s: Settings, clusters: list[dict], quotes: list[str],
                     pos: dict[str, int], item_emb: np.ndarray) -> tuple[list[dict], list[dict]]:
    """quotes[pos[item_id]] / item_emb[pos[item_id]]: verbatim quote and pain_summary
    embedding of an item. Returns (merged clusters, one log entry per LLM decision).

    Runs up to merge_rounds rounds. After each round the top-k neighbours are recomputed
    from the merged groups' centroids, so a group whose neighbour slots were first taken
    by its own near-duplicates can meet related groups once those duplicates are merged.
    Stops early when a round merges nothing. A question the judge has already answered
    (same names and same quotes on both sides) is never asked again."""
    if len(clusters) < 2 or s.merge_knn_k <= 0:
        return clusters, []
    decided: set[frozenset] = set()   # questions already answered
    decisions: list[dict] = []
    for rnd in range(1, max(1, s.merge_rounds) + 1):
        clusters, new = _merge_round(llm, s, clusters, quotes, pos, item_emb, decided, rnd)
        decisions += new
        if not any(d["same_problem"] for d in new):
            break
    return clusters, decisions


def anchor(c: dict) -> str:
    """The cluster's original canonical_pain (before any merge). Merge judgments always use
    this, never a merged name, so a group's description cannot broaden from round to round."""
    return c.get("anchor") or c["canonical"]


def _side_key(name: str, members: list[str]) -> tuple:
    """What the judge sees for one side: the name and the members whose quotes are shown."""
    return (name, tuple(members[:3]))


def _merge_prompt(a: dict, b: dict, quotes: list[str], pos: dict[str, int]) -> str:
    return (_describe("A", anchor(a), a["members"], quotes, pos) + "\n\n"
            + _describe("B", anchor(b), b["members"], quotes, pos))


def _prefetch_decisions(llm: LLM, s: Settings, clusters: list[dict], pairs: list[tuple[int, int, float]],
                        quotes: list[str], pos: dict[str, int], decided: set[frozenset]) -> None:
    """Speed only: asks the judge about every candidate pair of this round in parallel, so the
    answers are in the LLM cache. The sequential loop in _merge_round then makes exactly the same
    decisions as before (each answer depends only on the prompt), mostly from the cache; it asks
    afresh only for a pair whose head changed after an earlier merge in the same round. A pair that
    the loop skips (already in one group) costs one short call. Errors are left to the loop."""
    todo = []
    for i, j, _ in pairs:
        pair_id = frozenset({_side_key(anchor(clusters[i]), clusters[i]["members"]),
                             _side_key(anchor(clusters[j]), clusters[j]["members"])})
        if pair_id not in decided:
            todo.append(_merge_prompt(clusters[i], clusters[j], quotes, pos))
    if len(todo) < 2 or s.workers <= 1:
        return

    def ask(user: str) -> None:
        try:
            llm.json(MergeDecision, M2_MERGE_SYSTEM, user, purpose="m2_merge")
        except Exception:  # noqa: BLE001 - the sequential loop retries and reports
            pass
    with ThreadPoolExecutor(max_workers=s.workers) as ex:
        list(ex.map(ask, todo))


def _merge_round(llm: LLM, s: Settings, clusters: list[dict], quotes: list[str], pos: dict[str, int],
                 item_emb: np.ndarray, decided: set[frozenset], rnd: int) -> tuple[list[dict], list[dict]]:
    """One merge round over the current groups (see merge_duplicates)."""
    if len(clusters) < 2:
        return clusters, []
    cent = cluster_centroids(clusters, item_emb, pos)
    sizes = [len(c["members"]) for c in clusters]
    pairs = merge_candidates(cent, sizes, s.merge_knn_k, s.merge_knn_min_size, s.merge_max_pairs)
    knn = {(i, j) for i, j, _ in pairs}
    # Each group is represented by its largest cluster (its "head"). A candidate pair is
    # always decided between the two current heads, never between arbitrary members, so
    # A~B and B~C cannot chain A and C together. The head pair itself must be one of the
    # top-k neighbour pairs, so every cluster is only ever compared with its k nearest.
    # The judge always sees the head's ANCHOR: its original canonical_pain and its own first
    # quotes. merged_canonical_pain is kept only as the display name (name[root]).
    _prefetch_decisions(llm, s, clusters, pairs, quotes, pos, decided)
    uf, decisions, asked = _UnionFind(len(clusters)), [], set()
    head = list(range(len(clusters)))
    name = [c["canonical"] for c in clusters]      # display name of each group (by root)
    for i, j, _ in pairs:
        ri, rj = uf.find(i), uf.find(j)
        if ri == rj:
            continue
        hi, hj = head[ri], head[rj]
        key = (min(hi, hj), max(hi, hj))
        pair_id = frozenset({_side_key(anchor(clusters[hi]), clusters[hi]["members"]),
                             _side_key(anchor(clusters[hj]), clusters[hj]["members"])})
        if key in asked or key not in knn or pair_id in decided:
            continue
        asked.add(key)
        decided.add(pair_id)
        sim = float(cent[hi] @ cent[hj])
        user = _merge_prompt(clusters[hi], clusters[hj], quotes, pos)
        try:
            d = llm.json(MergeDecision, M2_MERGE_SYSTEM, user, purpose="m2_merge")
        except StructureError as e:
            log.warning("merge decision failed, kept apart: %s", e)
            continue
        bigger = ri if sizes[hi] >= sizes[hj] else rj
        new_name, note = merged_name(d, name[bigger])
        decisions.append({"round": rnd, "a": anchor(clusters[hi]), "b": anchor(clusters[hj]),
                          "a_size": sizes[hi], "b_size": sizes[hj],
                          "centroid_similarity": round(sim, 4), "same_problem": d.is_same_problem,
                          "merged_canonical_pain": d.merged_canonical_pain,
                          "reason": d.reason, "confidence": d.confidence, "note": note})
        if d.is_same_problem:
            uf.union(ri, rj)
            root = uf.find(ri)
            head[root] = hi if sizes[hi] >= sizes[hj] else hj
            name[root] = new_name
    groups: dict[int, list[int]] = {}
    for k in range(len(clusters)):
        groups.setdefault(uf.find(k), []).append(k)
    merged = []
    for root, ks in groups.items():
        if len(ks) == 1:
            merged.append(clusters[ks[0]])
            continue
        # head first: its members lead the list, so its own quotes stay the group's quotes
        ks.sort(key=lambda k: (k != head[root], -len(clusters[k]["members"])))
        merged.append({"members": [m for k in ks for m in clusters[k]["members"]],
                       "outliers": [o for k in ks for o in clusters[k]["outliers"]],
                       "canonical": name[root],                 # display only
                       "anchor": anchor(clusters[ks[0]]),       # used for every later judgment
                       "reason": "merged from: " + " / ".join(anchor(clusters[k]) for k in ks),
                       "method": clusters[ks[0]]["method"].split(":")[0] + "+merged"})
    return merged, decisions
