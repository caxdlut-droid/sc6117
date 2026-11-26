from __future__ import annotations

import numpy as np
from sklearn.cluster import AgglomerativeClustering


def l2_normalize(x: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return x / np.clip(n, 1e-12, None)


def cluster_embeddings(emb: np.ndarray, distance_threshold: float) -> np.ndarray:
    n = len(emb)
    if n == 0:
        return np.array([], dtype=int)
    if n == 1:
        return np.array([0])
    model = AgglomerativeClustering(n_clusters=None, metric="cosine", linkage="average",
                                    distance_threshold=distance_threshold)
    return model.fit_predict(l2_normalize(emb))


def cosine_sim(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return l2_normalize(np.atleast_2d(a)) @ l2_normalize(np.atleast_2d(b)).T
