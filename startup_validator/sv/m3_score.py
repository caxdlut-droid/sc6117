"""M3 Evidence scorer: LLM annotates each item; code computes every score."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

from .config import Settings
from .core.scoring import ItemSignal, score_cluster, sensitivity_top_k
from .core.textutil import age_months, verify_quote
from .db import Database
from .llm import LLM
from .prompts import M3_SYSTEM
from .schemas import PainExtraction, SignalAnnotation


def _annotate_one(llm: LLM, s: Settings, item_id: str, ext: PainExtraction) -> dict:
    ann = llm.parse(SignalAnnotation, M3_SYSTEM,
                    f"Summary: {ext.pain_summary}\nQuote: {ext.quote}", model=s.model_main)
    emotion, pay = int(ann.emotion_intensity), ann.payment_signal
    # Evidence phrases must really be in the quote; otherwise downgrade (never trust blindly).
    emo_ok = bool(ann.emotion_evidence) and verify_quote(ext.quote, ann.emotion_evidence)[0]
    if emotion >= 3 and not emo_ok:
        emotion = 2
    pay_ok = bool(ann.payment_evidence) and verify_quote(ext.quote, ann.payment_evidence)[0]
    if pay != "none" and not pay_ok:
        pay = "none"
    return {"item_id": item_id, "emotion_intensity": emotion, "payment_signal": pay,
            "emotion_evidence": ann.emotion_evidence if emo_ok else "",
            "payment_evidence": ann.payment_evidence if pay_ok else "",
            "downgraded": emotion != int(ann.emotion_intensity) or pay != ann.payment_signal}


def run_annotation(llm: LLM, db: Database, s: Settings) -> int:
    ids = {m for c in db.query("SELECT member_ids FROM clusters") for m in json.loads(c["member_ids"])}
    done = {r["item_id"] for r in db.query("SELECT item_id FROM annotations")}
    todo = []
    for r in db.query("SELECT item_id, data FROM pain_items WHERE accepted=1"):
        if r["item_id"] in ids and r["item_id"] not in done:
            todo.append((r["item_id"], PainExtraction.model_validate_json(r["data"])))
    with ThreadPoolExecutor(max_workers=s.workers) as ex:
        results = list(ex.map(lambda t: _annotate_one(llm, s, *t), todo))
    for r in results:
        db.put_json("annotations", "item_id", r["item_id"], r)
    return len(results)


def run_scoring(db: Database, s: Settings) -> list[dict]:
    pain = {r["item_id"]: PainExtraction.model_validate_json(r["data"])
            for r in db.query("SELECT item_id, data FROM pain_items WHERE accepted=1")}
    raw = {r["item_id"]: r for r in db.query("SELECT * FROM raw_posts")}
    ann = {r["item_id"]: json.loads(r["data"]) for r in db.query("SELECT item_id, data FROM annotations")}
    scored = []
    db.execute("DELETE FROM scores")
    for c in db.query("SELECT * FROM clusters"):
        sigs = []
        for iid in json.loads(c["member_ids"]):
            if iid not in ann or iid not in raw or iid not in pain:
                continue
            p, a = raw[iid], ann[iid]
            sigs.append(ItemSignal(iid, p["author_id"], p["platform"], age_months(p["post_date"]),
                                   a["emotion_intensity"], a["payment_signal"],
                                   p["source_url"], pain[iid].quote))
        if sigs:
            scored.append(score_cluster(c["cluster_id"], c["canonical_pain"], sigs, s.weights,
                                        min_authors=s.min_authors, min_platforms=s.min_platforms,
                                        half_life=s.half_life_months, freq_cap=s.freq_cap))
    sens = sensitivity_top_k({r["cluster_id"]: r["components"] for r in scored}, s.weights,
                             k=s.top_k_sensitivity)
    for r in scored:
        r["top_k_inclusion"] = sens.get(r["cluster_id"], 0.0)
    scored.sort(key=lambda r: r["evidence_score"], reverse=True)
    for rank, r in enumerate(scored, 1):
        r["rank"] = rank
        db.put_json("scores", "cluster_id", r["cluster_id"], r)
    return scored
