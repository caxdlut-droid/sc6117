"""Embeddings for M1 (profile vector), M2 (clustering) and M4 (pre-filter).

DeepSeek has no embedding endpoint, so we use the workflow's open alternative, BGE,
run locally through fastembed (ONNX, no GPU or torch needed). Vectors are cached in
SQLite. A TF-IDF backend exists for machines that cannot download the model; it is
fitted per call, so only vectors from the same call are comparable (that is how
M2 and M4 use it)."""
from __future__ import annotations

import threading

import numpy as np

from .config import Settings
from .db import Database
from .textutil import sha256_tag


def l2_normalize(x: np.ndarray) -> np.ndarray:
    x = np.atleast_2d(np.asarray(x, dtype=np.float32))
    return x / np.clip(np.linalg.norm(x, axis=1, keepdims=True), 1e-12, None)


def cosine_sim(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return l2_normalize(a) @ l2_normalize(b).T


_MODELS: dict = {}
_MODELS_LOCK = threading.Lock()


def shared_model(name: str):
    """One loaded model per process, shared by every user's workspace (~70 MB each otherwise)."""
    with _MODELS_LOCK:
        if name not in _MODELS:
            from fastembed import TextEmbedding
            _MODELS[name] = TextEmbedding(model_name=name)
        return _MODELS[name]


class Embedder:
    def __init__(self, settings: Settings, db: Database):
        self.s, self.db, self._model = settings, db, None

    def embed(self, texts: list[str]) -> np.ndarray:
        texts = [(t or " ").strip()[:4000] or " " for t in texts]
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)
        if self.s.embed_backend == "tfidf":
            return self._tfidf(texts)
        return self._fastembed(texts)

    def _tfidf(self, texts: list[str]) -> np.ndarray:
        from sklearn.feature_extraction.text import TfidfVectorizer
        mat = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit_transform(texts)
        return l2_normalize(mat.toarray())

    def _fastembed(self, texts: list[str]) -> np.ndarray:
        keys = [sha256_tag(f"{self.s.embed_model}|{t}") for t in texts]
        vecs: dict[str, np.ndarray] = {}
        for k in set(keys):
            row = self.db.query("SELECT vec FROM embed_cache WHERE key=?", (k,))
            if row:
                vecs[k] = np.frombuffer(row[0]["vec"], dtype=np.float32)
        todo = [(k, t) for k, t in dict(zip(keys, texts)).items() if k not in vecs]
        if todo:
            if self._model is None:
                self._model = shared_model(self.s.embed_model)
            for (k, _), v in zip(todo, self._model.embed([t for _, t in todo])):
                v = np.asarray(v, dtype=np.float32)
                vecs[k] = v
                self.db.execute("INSERT OR REPLACE INTO embed_cache(key, vec) VALUES (?, ?)",
                                (k, v.tobytes()))
        return l2_normalize(np.vstack([vecs[k] for k in keys]))
