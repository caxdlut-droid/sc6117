"""M3-B cluster scoring (workflow 4.4). The LLM only supplies per-item annotations;
every number here is computed in code so it is reproducible and auditable.

  frequency f = min(1, ln(1 + n_authors) / ln(1 + 30))      one vote per author
  emotion   e = (mean(emotion_intensity) - 1) / 4
  recency   r = mean(0.5 ^ (age_months / 12))                half-life 12 months
  payment   p = min(1, (direct + min(1.5, indirect)) / 3)
              direct   = sum of 1.0 per explicit_wtp / current_spend (uncapped up to p = 1)
              indirect = sum of 0.6 per workaround / switching_intent, capped at 1.5
                         (so indirect signals alone give at most p = 0.5)
  evidence_score = 100 * (0.30 f + 0.25 e + 0.20 r + 0.25 p)
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import mean

PAY_WEIGHTS = {"explicit_wtp": 1.0, "current_spend": 1.0,
               "workaround": 0.6, "switching_intent": 0.6, "none": 0.0}
DIRECT_PAY = ("explicit_wtp", "current_spend")
INDIRECT_PAY = ("workaround", "switching_intent")
INDIRECT_CAP = 1.5   # raw cap: indirect signals alone contribute at most 1.5 / 3 = 0.5
DEFAULT_WEIGHTS = {"frequency": 0.30, "emotion": 0.25, "recency": 0.20, "payment": 0.25}
COMPONENTS = ("frequency", "emotion", "recency", "payment")
UNKNOWN_DATE_RECENCY = 0.5   # an item without a date counts as one half-life old


@dataclass
class ItemSignal:
    item_id: str
    author_id_hash: str
    platform: str
    age_months: float | None
    emotion_intensity: int
    payment_signal: str
    source_url: str
    quote: str
    post_date: str | None = None


def _strength(it: ItemSignal) -> tuple[float, int]:
    return PAY_WEIGHTS.get(it.payment_signal, 0.0), it.emotion_intensity


def dedupe_by_author(items: list[ItemSignal]) -> list[ItemSignal]:
    """Same author, several items -> counted once (keep the strongest item).
    Items without an author hash cannot be linked, so each counts separately."""
    best: dict[str, ItemSignal] = {}
    for it in items:
        key = it.author_id_hash or f"item:{it.item_id}"
        if key not in best or _strength(it) > _strength(best[key]):
            best[key] = it
    return list(best.values())


def frequency_score(n_authors: int, cap: int = 30) -> float:
    if n_authors <= 0:
        return 0.0
    return min(1.0, math.log(1 + n_authors) / math.log(1 + cap))


def emotion_score(items: list[ItemSignal]) -> float:
    return (mean(i.emotion_intensity for i in items) - 1) / 4 if items else 0.0


def recency_score(items: list[ItemSignal], half_life: float = 12.0) -> float:
    if not items:
        return 0.0
    return mean(UNKNOWN_DATE_RECENCY if i.age_months is None
                else 0.5 ** (max(i.age_months, 0.0) / half_life) for i in items)


def payment_score(items: list[ItemSignal]) -> float:
    """Direct signals count fully; indirect ones (a workaround, looking for an alternative)
    are capped so that many workarounds without anyone willing to pay stay at <= 0.5."""
    direct = sum(PAY_WEIGHTS[i.payment_signal] for i in items if i.payment_signal in DIRECT_PAY)
    indirect = sum(PAY_WEIGHTS[i.payment_signal] for i in items if i.payment_signal in INDIRECT_PAY)
    return min(1.0, (direct + min(INDIRECT_CAP, indirect)) / 3.0)


def payment_breakdown(items: list[ItemSignal]) -> dict[str, int]:
    """Plan M3: already paying, stated willingness to pay, indirect signals and no payment
    evidence are shown separately (counts of independent authors)."""
    c = {"already_paying": 0, "stated_wtp": 0, "indirect": 0, "none": 0}
    for i in items:
        if i.payment_signal == "current_spend":
            c["already_paying"] += 1
        elif i.payment_signal == "explicit_wtp":
            c["stated_wtp"] += 1
        elif i.payment_signal in INDIRECT_PAY:
            c["indirect"] += 1
        else:
            c["none"] += 1
    return c


def weighted_total(scores: dict[str, float], weights: dict[str, float]) -> float:
    wsum = sum(weights[k] for k in COMPONENTS)
    return 100.0 * sum(weights[k] * scores[k] for k in COMPONENTS) / wsum


def score_cluster(cluster_id: str, canonical_pain: str, items: list[ItemSignal],
                  weights: dict[str, float] | None = None, *, min_authors: int = 5,
                  min_platforms: int = 2, half_life: float = 12.0, freq_cap: int = 30,
                  stale_months: float = 24.0) -> dict:
    """Returns a dict matching the workflow's cluster-score JSON schema."""
    weights = dict(weights or DEFAULT_WEIGHTS)
    uniq = dedupe_by_author(items)
    platforms = {i.platform for i in uniq}
    scores = {
        "frequency": round(frequency_score(len(uniq), freq_cap), 4),
        "emotion": round(emotion_score(uniq), 4),
        "recency": round(recency_score(uniq, half_life), 4),
        "payment": round(payment_score(uniq), 4),
    }
    flags = []
    # Workflow penalty: n_authors < 5 OR only one source platform -> low_evidence.
    if len(uniq) < min_authors or len(platforms) < min_platforms:
        flags.append("low_evidence")
    if len(platforms) < min_platforms:
        flags.append("single_platform")
    ages = [i.age_months for i in uniq if i.age_months is not None]
    if ages and mean(ages) > stale_months:
        flags.append("stale")
    if scores["payment"] == 0:
        flags.append("no_payment_signal")
    ordered = sorted(uniq, key=lambda i: (-PAY_WEIGHTS.get(i.payment_signal, 0.0),
                                          -i.emotion_intensity, i.item_id))
    return {
        "cluster_id": cluster_id,
        "canonical_pain": canonical_pain,
        "n_items": len(items),
        "n_authors": len(uniq),
        "n_platforms": len(platforms),
        "scores": scores,
        "evidence_score": round(weighted_total(scores, weights), 2),
        "weights": weights,
        "flags": flags,
        "payment_breakdown": payment_breakdown(uniq),
        "evidence": [{"item_id": i.item_id, "source_url": i.source_url, "quote": i.quote,
                      "post_date": (i.post_date or "")[:10] or None,
                      "emotion_intensity": i.emotion_intensity,
                      "payment_signal": i.payment_signal, "platform": i.platform}
                     for i in ordered],
    }


def perturbed_weights(base: dict[str, float], delta: float = 0.1) -> list[tuple[str, dict]]:
    """Each weight +/- delta (clipped at 0), renormalised to sum to 1."""
    out = []
    for k in COMPONENTS:
        for sign in (+1, -1):
            w = dict(base)
            w[k] = max(0.0, w[k] + sign * delta)
            total = sum(w.values())
            out.append((f"{k}{'+' if sign > 0 else '-'}{delta}",
                        {c: v / total for c, v in w.items()}))
    return out


def top_k_ids(cluster_scores: dict[str, dict[str, float]], weights: dict, k: int) -> list[str]:
    ranked = sorted(cluster_scores, key=lambda cid: (-weighted_total(cluster_scores[cid], weights), cid))
    return ranked[:k]


def sensitivity(cluster_scores: dict[str, dict[str, float]], base: dict[str, float],
                delta: float = 0.1, k: int = 5) -> dict:
    """Workflow 4.4: move each weight by +/- delta and check whether the top-k is stable.
    Returns the base top-k, the share of variants keeping each cluster in the top-k,
    and the mean Jaccard overlap between the base and perturbed top-k sets."""
    if not cluster_scores:
        return {"base_top_k": [], "variants": [], "in_top_k_share": {}, "mean_jaccard": None}
    base_top = top_k_ids(cluster_scores, base, k)
    variants, counts, jaccards = [], {cid: 0 for cid in cluster_scores}, []
    for label, w in perturbed_weights(base, delta):
        top = top_k_ids(cluster_scores, w, k)
        for cid in top:
            counts[cid] += 1
        inter, union = set(top) & set(base_top), set(top) | set(base_top)
        jaccards.append(len(inter) / len(union) if union else 1.0)
        variants.append({"variant": label, "top_k": top, "same_set": set(top) == set(base_top)})
    n = len(variants)
    return {"base_top_k": base_top, "variants": variants,
            "in_top_k_share": {cid: c / n for cid, c in counts.items()},
            "mean_jaccard": round(mean(jaccards), 4)}
