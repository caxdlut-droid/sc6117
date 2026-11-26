"""M2-B: embedding + HDBSCAN (or hierarchical) clustering -> LLM names each cluster and
flags outliers (workflow 4.2). The LLM cannot add or delete members: outlier ids that
are not in the cluster are ignored, and flagged outliers are moved to their own
single-item clusters so every source is kept."""
from __future__ import annotations

import json
import logging

import numpy as np

from .config import Settings
from .db import Database
from .embed import Embedder, l2_normalize
from .llm import LLM, StructureError
from .m2_extract import accepted_items
from .prompts import M2_CLUSTER_SYSTEM
from .schemas import ClusterLabel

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
    db.execute("DELETE FROM clusters")
    for n, c in enumerate(final, 1):
        db.execute("INSERT INTO clusters(cluster_id, canonical_pain, member_ids, outlier_ids, reason, method) "
                   "VALUES (?,?,?,?,?,?)",
                   (f"C{n:03d}", c["canonical"], json.dumps(c["members"]), json.dumps(c["outliers"]),
                    c["reason"], c["method"]))
    multi = sum(len(c["members"]) > 1 for c in final)
    return {"items": len(items), "clusters": len(final), "multi_item_clusters": multi,
            "outliers_moved": sum(len(c["outliers"]) for c in final)}
