"""M3 Evidence Scorer.
M3-A: the LLM annotates each item (emotion 1-5, payment signal) - workflow 4.3.
M3-B: code computes frequency, emotion, recency, payment and the weighted score
      (workflow 4.4, see scoring.py), then a +/-0.1 weight sensitivity check.

Guardrails:
  * emotion_evidence / payment_evidence must really appear in the quote; if not, the
    annotation is downgraded (emotion >= 3 -> 2, payment -> none);
  * explicit_wtp whose evidence only says the user is forced to pay ("unless you pay
    for pro") and contains no first-person willingness ("I'd pay") -> none.
Annotations carry a prompt version; changing M3_SYSTEM re-annotates everything.

classify_subjects() then marks each strong cluster as "problem" (the user's own task or
situation) or "product" (a complaint about one existing app: crashes, paywalls, removed
features...). The evidence score is unchanged; M4 ranks problem clusters first and the
report lists product complaints apart, as gaps competitors leave open."""
from __future__ import annotations

import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor

from .config import Settings
from .db import Database
from .llm import LLM, StructureError
from .m2_extract import accepted_items
from .prompts import M3_SUBJECT_SYSTEM, M3_SYSTEM
from .schemas import SignalAnnotation, SubjectBatch
from .scoring import ItemSignal, score_cluster, sensitivity
from .textutil import age_months, quote_ok, sha256_tag

log = logging.getLogger(__name__)
PROMPT_VERSION = sha256_tag(M3_SYSTEM)[7:19]
_FORCED = re.compile(r"\b(unless|have to|has to|had to|need to|needs to|forced?|forcing|must|require[sd]?)\b", re.I)
_WILLING = re.compile(r"\b(i'?d|i would|we'?d|we would|would(?:'ve| have)?|happy to|willing to|gladly|"
                      r"don'?t mind|wouldn'?t mind)\b", re.I)


def forced_not_willing(evidence: str) -> bool:
    """True for 'you have to pay' style evidence with no first-person willingness to pay."""
    return bool(_FORCED.search(evidence)) and not _WILLING.search(evidence)


def annotate_one(llm: LLM, item: dict) -> dict:
    ext = item["extraction"]
    out = {"item_id": item["item_id"]}
    try:
        a = llm.json(SignalAnnotation, M3_SYSTEM,
                     f"Summary: {ext['pain_summary']}\nQuote: {ext['quote']}", purpose="m3_annotate")
    except StructureError as e:
        return {**out, "status": "structure_error", "error": str(e)[:300]}
    emotion, pay = a.emotion_intensity, a.payment_signal
    emo_ok = bool(a.emotion_evidence) and quote_ok(ext["quote"], a.emotion_evidence)
    pay_ok = bool(a.payment_evidence) and quote_ok(ext["quote"], a.payment_evidence)
    if emotion >= 3 and not emo_ok:
        emotion = 2
    if pay != "none" and not pay_ok:
        pay = "none"
    if pay == "explicit_wtp" and forced_not_willing(a.payment_evidence):
        pay = "none"
    return {**out, "status": "ok", "prompt_version": PROMPT_VERSION,
            "emotion_intensity": emotion, "payment_signal": pay,
            "emotion_evidence": a.emotion_evidence if emo_ok else "",
            "payment_evidence": a.payment_evidence if pay_ok else "",
            "llm_raw": a.model_dump(),
            "downgraded": emotion != a.emotion_intensity or pay != a.payment_signal}


def run_annotation(llm: LLM, db: Database, s: Settings) -> dict:
    in_clusters = {m for c in db.query("SELECT member_ids FROM clusters")
                   for m in json.loads(c["member_ids"])}
    done = {r["item_id"] for r in db.query("SELECT item_id, data FROM annotations")
            if json.loads(r["data"]).get("status") == "ok"
            and json.loads(r["data"]).get("prompt_version") == PROMPT_VERSION}
    todo = [it for it in accepted_items(db) if it["item_id"] in in_clusters and it["item_id"] not in done]
    with ThreadPoolExecutor(max_workers=s.workers) as ex:
        results = list(ex.map(lambda it: annotate_one(llm, it), todo))
    for r in results:
        db.put_json("annotations", "item_id", r["item_id"], r)
    return {"annotated": sum(r["status"] == "ok" for r in results),
            "structure_errors": sum(r["status"] != "ok" for r in results),
            "downgraded": sum(bool(r.get("downgraded")) for r in results)}


def run_scoring(db: Database, s: Settings) -> list[dict]:
    items = {it["item_id"]: it for it in accepted_items(db)}
    ann = {a["item_id"]: a for a in db.all_json("annotations") if a.get("status") == "ok"}
    scored = []
    for c in db.query("SELECT * FROM clusters ORDER BY cluster_id"):
        sigs = []
        for iid in json.loads(c["member_ids"]):
            if iid not in items or iid not in ann:
                continue
            it, a = items[iid], ann[iid]
            sigs.append(ItemSignal(iid, it["author_id_hash"], it["platform"], age_months(it["post_date"]),
                                   a["emotion_intensity"], a["payment_signal"], it["source_url"],
                                   it["extraction"]["quote"], it.get("post_date")))
        if sigs:
            scored.append(score_cluster(c["cluster_id"], c["canonical_pain"], sigs, s.weights,
                                        min_authors=s.min_authors, min_platforms=s.min_platforms,
                                        half_life=s.half_life_months, freq_cap=s.freq_cap,
                                        stale_months=s.stale_months))
    # Denominator for frequency (plan M3: "frequency within the sample has an explicit
    # denominator"): independent authors among all annotated accepted items.
    total_authors = len({(items[i]["author_id_hash"] or f"item:{i}") for i in ann if i in items})
    for r in scored:
        r["total_authors"] = total_authors
        r["author_share"] = round(r["n_authors"] / total_authors, 4) if total_authors else None
    sens = sensitivity({r["cluster_id"]: r["scores"] for r in scored}, s.weights,
                       s.sensitivity_delta, s.top_k)
    for r in scored:
        r["top_k_stability"] = round(sens["in_top_k_share"].get(r["cluster_id"], 0.0), 3)
    scored.sort(key=lambda r: (-r["evidence_score"], r["cluster_id"]))
    db.execute("DELETE FROM scores")
    for rank, r in enumerate(scored, 1):
        r["rank"] = rank
        db.put_json("scores", "cluster_id", r["cluster_id"], r)
    db.put_json("meta", "key", "m3_sensitivity", sens)
    return scored


def classify_subjects(llm: LLM, db: Database, top: int = 40, batch: int = 20) -> dict:
    """Marks the top clusters by evidence as subject "problem" or "product" (stored on the score
    row). Clusters not judged (beyond `top`, invented or missing ids, a failed call) stay
    "problem", which is the behaviour before this step existed."""
    scores = load_scores(db)
    judged: dict[str, tuple[str, str]] = {}
    head = scores[:top]
    for i in range(0, len(head), batch):
        part = head[i:i + batch]
        listing = []
        for c in part:
            quotes = " | ".join(f'"{e["quote"][:150]}"' for e in (c.get("evidence") or [])[:2])
            listing.append(f"[{c['cluster_id']}] {c['canonical_pain']}\n  quotes: {quotes or '-'}")
        try:
            out = llm.json(SubjectBatch, M3_SUBJECT_SYSTEM, "CLUSTERS\n" + "\n".join(listing),
                           purpose="m3_subject")
        except Exception as e:  # noqa: BLE001  - a failed call keeps the default
            log.warning("subject classification failed: %s", str(e)[:200])
            continue
        ids = {c["cluster_id"] for c in part}
        judged.update({x.cluster_id: (x.subject, x.reason) for x in out.items if x.cluster_id in ids})
    for c in scores:
        subject, reason = judged.get(c["cluster_id"], ("problem", "not judged"))
        c["subject"], c["subject_reason"] = subject, reason
        db.put_json("scores", "cluster_id", c["cluster_id"], c)
    return {"problem": sum(c["subject"] == "problem" for c in scores),
            "product": sum(c["subject"] == "product" for c in scores)}


def is_product(c: dict) -> bool:
    return c.get("subject") == "product"


def product_complaints(db: Database, n: int = 8) -> list[dict]:
    """The strongest clusters that complain about an existing product, for the report."""
    return [{k: c.get(k) for k in ("cluster_id", "canonical_pain", "evidence_score", "rank", "n_authors",
                                   "n_platforms", "flags", "subject_reason")}
            | {"evidence": (c.get("evidence") or [])[:3]}
            for c in load_scores(db) if is_product(c)][:n]


def load_scores(db: Database) -> list[dict]:
    return sorted(db.all_json("scores"), key=lambda r: r["rank"])


def trend_check(keyword: str, geo: str = "SG", timeframe: str = "today 5-y") -> dict:
    """Optional auxiliary data (workflow M3): Google Trends interest for a short keyword.
    Requires `uv sync --group trends`. pytrends is unofficial and may be rate-limited."""
    from pytrends.request import TrendReq
    py = TrendReq(hl="en-US", tz=480)
    py.build_payload([keyword], timeframe=timeframe, geo=geo)
    df = py.interest_over_time()
    if df.empty:
        return {"keyword": keyword, "geo": geo, "status": "no_data"}
    series = df[keyword]
    last, prev = series.iloc[-52:].mean(), series.iloc[-104:-52].mean()
    return {"keyword": keyword, "geo": geo, "timeframe": timeframe,
            "mean_last_12m": round(float(last), 1), "mean_prev_12m": round(float(prev), 1),
            "change_pct": round(100 * (last - prev) / prev, 1) if prev else None,
            "source": f"https://trends.google.com/trends/explore?geo={geo}&q={keyword.replace(' ', '%20')}"}
