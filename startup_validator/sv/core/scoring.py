"""M3 scoring maths. The LLM only supplies per-item annotations; every number
here is computed in code so it is reproducible and auditable."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from statistics import mean

import numpy as np

PAY_WEIGHTS = {"explicit_wtp": 1.0, "current_spend": 1.0,
               "workaround": 0.6, "switching_intent": 0.6, "none": 0.0}
DEFAULT_WEIGHTS = {"frequency": 0.30, "emotion": 0.25, "recency": 0.20, "payment": 0.25}
COMPONENTS = ("frequency", "emotion", "recency", "payment")


@dataclass
class ItemSignal:
    item_id: str
    author_id: str
    platform: str
    age_months: float | None
    emotion_intensity: int
    payment_signal: str
    source_url: str
    quote: str


def _rank_key(it: ItemSignal):
    return (PAY_WEIGHTS.get(it.payment_signal, 0.0), it.emotion_intensity)


def dedupe_by_author(items: list[ItemSignal]) -> list[ItemSignal]:
    """One vote per author: keep the strongest item. Anonymous items stay distinct."""
    best: dict[str, ItemSignal] = {}
    for it in items:
        key = it.author_id or it.item_id
        if key not in best or _rank_key(it) > _rank_key(best[key]):
            best[key] = it
    return list(best.values())


def frequency_score(n_authors: int, cap: int = 30) -> float:
    return min(1.0, math.log1p(n_authors) / math.log1p(cap)) if n_authors > 0 else 0.0


def emotion_score(items: list[ItemSignal]) -> float:
    return (mean(i.emotion_intensity for i in items) - 1) / 4 if items else 0.0


def recency_score(items: list[ItemSignal], half_life: float = 12.0) -> float:
    if not items:
        return 0.0
    return mean(0.5 if i.age_months is None else 0.5 ** (max(i.age_months, 0) / half_life)
                for i in items)


def payment_score(items: list[ItemSignal]) -> float:
    return min(1.0, sum(PAY_WEIGHTS.get(i.payment_signal, 0.0) for i in items) / 3.0)


def score_cluster(cluster_id: str, canonical_pain: str, items: list[ItemSignal],
                  weights: dict | None = None, *, min_authors: int = 5,
                  min_platforms: int = 2, half_life: float = 12.0,
                  freq_cap: int = 30, stale_months: float = 24.0) -> dict:
    weights = weights or DEFAULT_WEIGHTS
    wsum = sum(weights[k] for k in COMPONENTS)
    uniq = dedupe_by_author(items)
    platforms = {i.platform for i in uniq}
    comp = {
        "frequency": frequency_score(len(uniq), freq_cap),
        "emotion": emotion_score(uniq),
        "recency": recency_score(uniq, half_life),
        "payment": payment_score(uniq),
    }
    total = 100 * sum(weights[k] * comp[k] for k in COMPONENTS) / wsum
    ages = [i.age_months for i in uniq if i.age_months is not None]
    flags = []
    if len(uniq) < min_authors:
        flags.append("low_evidence")
    if len(platforms) < min_platforms:
        flags.append("single_platform")
    if ages and mean(ages) > stale_months:
        flags.append("stale")
    if comp["payment"] == 0:
        flags.append("no_payment_signal")
    qualifies = not ({"low_evidence", "single_platform", "no_payment_signal"} & set(flags))
    evidence = sorted(uniq, key=lambda i: (-PAY_WEIGHTS.get(i.payment_signal, 0), -i.emotion_intensity))
    return {
        "cluster_id": cluster_id, "canonical_pain": canonical_pain,
        "n_items": len(items), "n_authors": len(uniq), "n_platforms": len(platforms),
        "components": comp, "evidence_score": round(total, 2),
        "weights": weights, "flags": flags, "qualifies": qualifies,
        "evidence": [asdict(i) for i in evidence],
    }


def sensitivity_top_k(components: dict[str, dict[str, float]], base_weights: dict,
                      k: int = 5, n_samples: int = 1000, concentration: float = 40.0,
                      seed: int = 0) -> dict[str, float]:
    """Share of random weight vectors (Dirichlet around the defaults) in which each
    cluster lands in the top-k. High share = robust to the arbitrary weights."""
    ids = list(components)
    if not ids:
        return {}
    rng = np.random.default_rng(seed)
    alpha = np.array([base_weights[c] for c in COMPONENTS]) * concentration
    W = rng.dirichlet(alpha, size=n_samples)                       # S x 4
    X = np.array([[components[i][c] for c in COMPONENTS] for i in ids])  # C x 4
    top = np.argsort(-(X @ W.T), axis=0)[:min(k, len(ids))]
    counts = np.bincount(top.ravel(), minlength=len(ids))
    return {ids[i]: float(counts[i] / n_samples) for i in range(len(ids))}
