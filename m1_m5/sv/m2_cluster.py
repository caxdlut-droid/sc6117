"""M2-B: embedding + hierarchical (or HDBSCAN) clustering -> LLM names each cluster and
flags outliers (workflow 4.2). The LLM cannot add or delete members: outlier ids that
are not in the cluster are ignored, and flagged outliers are moved to their own
single-item clusters so every source is kept.

Second pass (merge): clusters whose names are close in embedding space (cosine >=
merge_similarity) are shown to the LLM in pairs; only pairs it confirms as the same
problem are merged. Decisions are always made between the two groups' representative
(largest) clusters, so merges cannot chain through intermediate clusters. Every
decision is stored in meta 'm2_merges' for audit."""
from __future__ import annotations

import json
import logging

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


def run_clustering(llm: LLM, embedder: Embedder, db: Database, s: Settings) -> dict:
    items = accepted_items(db)
    if not items:
        raise SystemExit("No accepted pain items. Run collect + extract first.")
    summaries = [it["extraction"]["pain_summary"] for it in items]
    emb = embedder.embed(summaries)
    labels = cluster_embeddings(emb, s.cluster_method, s.min_cluster_size, s.agglo_distance)
    final: list[dict] = []
    for idx in group_labels(labels):
        ids = [items[i]["item_id"] for i in idx]
        if len(idx) == 1:
            final.append({"members": ids, "outliers": [], "canonical": summaries[idx[0]],
                          "reason": "single item", "method": f"{s.cluster_method}:single"})
            continue
        # Large clusters: show the LLM only the items closest to the centroid, so the
        # answer (and any outlier list) stays short. Outliers can only come from that sample.
        shown = idx
        if len(idx) > s.label_sample:
            centroid = emb[idx].mean(axis=0)
            shown = [idx[j] for j in np.argsort(-(emb[idx] @ centroid))[:s.label_sample]]
        listing = "\n".join(f"[{items[i]['item_id']}] {summaries[i]}" for i in shown)
        try:
            lab = llm.json(ClusterLabel, M2_CLUSTER_SYSTEM, listing, purpose="m2_cluster")
        except StructureError as e:
            log.warning("cluster label failed, kept unlabeled: %s", e)
            final.append({"members": ids, "outliers": [], "canonical": summaries[idx[0]],
                          "reason": "label failed: needs manual review", "method": s.cluster_method})
            continue
        outliers = [o for o in dict.fromkeys(lab.outlier_ids) if o in ids]   # no invented ids
        members = [i for i in ids if i not in outliers]
        if not members:      # the LLM may not empty a cluster
            members, outliers = ids, []
        final.append({"members": members, "outliers": outliers, "canonical": lab.canonical_pain,
                      "reason": lab.reason, "method": s.cluster_method})
        for o in outliers:   # keep every source: outliers become their own clusters
            j = ids.index(o)
            final.append({"members": [o], "outliers": [], "canonical": summaries[idx[j]],
                          "reason": "flagged as outlier of another cluster",
                          "method": f"{s.cluster_method}:outlier"})
    final, decisions = merge_duplicates(llm, embedder, s, final, summaries,
                                        {it["item_id"]: k for k, it in enumerate(items)})
    final.sort(key=lambda c: -len(c["members"]))
    db.put_json("meta", "key", "m2_merges", {"decisions": decisions})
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
            "merges_confirmed": sum(d["same_problem"] for d in decisions)}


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


def merge_candidates(name_emb: np.ndarray, sizes: list[int], threshold: float,
                     max_pairs: int) -> list[tuple[int, int, float]]:
    """Pairs (i, j, sim) with name similarity >= threshold where at least one side has
    2+ members (two singletons are left to clustering), most similar first."""
    sim = name_emb @ name_emb.T
    pairs = [(i, j, float(sim[i, j])) for i in range(len(sizes)) for j in range(i + 1, len(sizes))
             if sim[i, j] >= threshold and max(sizes[i], sizes[j]) > 1]
    return sorted(pairs, key=lambda p: -p[2])[:max_pairs]


def _describe(c: dict, summaries: list[str], pos: dict[str, int], k: int = 5) -> str:
    examples = "\n".join(f"  - {summaries[pos[m]]}" for m in c["members"][:k])
    return f"{c['canonical']}\n  examples:\n{examples}"


def merge_duplicates(llm: LLM, embedder: Embedder, s: Settings, clusters: list[dict],
                     summaries: list[str], pos: dict[str, int]) -> tuple[list[dict], list[dict]]:
    if len(clusters) < 2 or s.merge_similarity >= 1:
        return clusters, []
    name_emb = embedder.embed([c["canonical"] for c in clusters])
    sizes = [len(c["members"]) for c in clusters]
    pairs = merge_candidates(name_emb, sizes, s.merge_similarity, s.merge_max_pairs)
    # Each group is represented by its largest cluster (its "head"). A candidate pair is
    # always decided between the two current heads, never between arbitrary members, so
    # A~B and B~C cannot chain A and C together without A's group head matching C's.
    uf, decisions, asked = _UnionFind(len(clusters)), [], set()
    head = list(range(len(clusters)))
    for i, j, _ in pairs:
        ri, rj = uf.find(i), uf.find(j)
        if ri == rj:
            continue
        hi, hj = head[ri], head[rj]
        if (min(hi, hj), max(hi, hj)) in asked:
            continue
        sim = float(name_emb[hi] @ name_emb[hj])
        if sim < s.merge_similarity:
            continue
        asked.add((min(hi, hj), max(hi, hj)))
        user = (f"A: {_describe(clusters[hi], summaries, pos)}\n\n"
                f"B: {_describe(clusters[hj], summaries, pos)}")
        try:
            d = llm.json(MergeDecision, M2_MERGE_SYSTEM, user, purpose="m2_merge")
        except StructureError as e:
            log.warning("merge decision failed, kept apart: %s", e)
            continue
        decisions.append({"a": clusters[hi]["canonical"], "b": clusters[hj]["canonical"],
                          "similarity": round(sim, 4), "same_problem": d.same_problem,
                          "reason": d.reason})
        if d.same_problem:
            uf.union(ri, rj)
            root = uf.find(ri)
            head[root] = hi if sizes[hi] >= sizes[hj] else hj
    groups: dict[int, list[int]] = {}
    for k in range(len(clusters)):
        groups.setdefault(uf.find(k), []).append(k)
    merged = []
    for ks in groups.values():
        if len(ks) == 1:
            merged.append(clusters[ks[0]])
            continue
        ks.sort(key=lambda k: -len(clusters[k]["members"]))
        head = clusters[ks[0]]   # the largest cluster keeps its name; no new text is generated
        merged.append({"members": [m for k in ks for m in clusters[k]["members"]],
                       "outliers": [o for k in ks for o in clusters[k]["outliers"]],
                       "canonical": head["canonical"],
                       "reason": head["reason"] + " | merged with: "
                                 + " / ".join(clusters[k]["canonical"] for k in ks[1:]),
                       "method": head["method"].split(":")[0] + "+merged"})
    return merged, decisions
