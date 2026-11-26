"""M2 extraction: prefilter -> mini-model screen -> main-model extraction -> quote
verification. A pain item is only accepted if its quote is found in the post."""
from __future__ import annotations

import json
import logging
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .config import Settings
from .core.clustering import cluster_embeddings
from .core.textutil import verify_quote
from .db import Database
from .llm import LLM
from .prompts import M2_CLUSTER_SYSTEM, M2_EXTRACT_SYSTEM, M2_SCREEN_SYSTEM
from .schemas import ClusterLabel, PainExtraction, PainScreen

log = logging.getLogger(__name__)

HINTS = re.compile(
    r"\b(wish|why (is|are) there no|annoying|frustrat\w*|can'?t find|hate|struggl\w*|"
    r"waste|alternative to|pay for|paying|too expensive|no way to|nightmare|painful|"
    r"tedious|manually|workaround|sucks|terrible|any(one)? know)\b", re.I)


def prefilter(post: dict) -> bool:
    if post.get("rating") is not None and post["rating"] <= 3:
        return True  # low-star reviews are complaints by construction
    return bool(HINTS.search(post["text"]))


def _user_prompt(post: dict, domain: str) -> str:
    return (f"Domain focus: {domain or 'any'}\nPlatform: {post['platform']}\n"
            f'Post text:\n"""\n{post["text"][:6000]}\n"""')


def process_post(llm: LLM, s: Settings, post: dict, domain: str) -> dict:
    row = {"item_id": post["item_id"], "stage": "prefilter", "accepted": 0,
           "quote_verified": 0, "verify_method": "", "excluded_reason": "", "data": None}
    if not prefilter(post):
        return row
    prompt = _user_prompt(post, domain)
    row["stage"] = "screen"
    if not llm.parse(PainScreen, M2_SCREEN_SYSTEM, prompt, model=s.model_mini).is_complaint:
        return row
    ext = llm.parse(PainExtraction, M2_EXTRACT_SYSTEM, prompt, model=s.model_extract)
    ext.confidence = min(1.0, max(0.0, ext.confidence))
    ext.quote = ext.quote[:300]
    row["stage"], row["data"] = "extract", ext.model_dump_json()
    if not ext.is_pain_point:
        row["excluded_reason"] = "not_pain_point"
        return row
    ok, method = verify_quote(post["text"], ext.quote, s.fuzzy_quote_threshold)
    row["quote_verified"], row["verify_method"] = int(ok), method
    if not ok:
        row["excluded_reason"] = "quote_not_in_source"
    elif ext.is_sarcasm or ext.is_one_off_event or ext.is_rant_only:
        row["excluded_reason"] = ("sarcasm" if ext.is_sarcasm else
                                  "one_off" if ext.is_one_off_event else "rant_only")
    else:
        row["accepted"] = 1
    return row


def run_extraction(llm: LLM, db: Database, s: Settings, domain: str = "",
                   limit: int | None = None) -> dict:
    todo = db.query("SELECT * FROM raw_posts WHERE item_id NOT IN (SELECT item_id FROM pain_items)"
                    + (f" LIMIT {int(limit)}" if limit else ""))
    log.info("extracting %d posts", len(todo))
    with ThreadPoolExecutor(max_workers=s.workers) as ex:
        results = list(ex.map(lambda p: process_post(llm, s, p, domain), todo))
    for r in results:
        db.execute("INSERT OR REPLACE INTO pain_items(item_id, stage, accepted, quote_verified, "
                   "verify_method, excluded_reason, data) VALUES (?,?,?,?,?,?,?)",
                   (r["item_id"], r["stage"], r["accepted"], r["quote_verified"],
                    r["verify_method"], r["excluded_reason"], r["data"]))
    return dict(Counter(("accepted" if r["accepted"] else r["excluded_reason"] or r["stage"])
                        for r in results))


def run_clustering(llm: LLM, db: Database, s: Settings) -> int:
    rows = db.query("SELECT item_id, data FROM pain_items WHERE accepted=1")
    if not rows:
        raise SystemExit("No accepted pain items. Run collect + extract first.")
    items = [(r["item_id"], PainExtraction.model_validate_json(r["data"])) for r in rows]
    emb = llm.embed([it.pain_summary for _, it in items])
    fine = cluster_embeddings(emb, s.fine_distance)
    coarse = cluster_embeddings(emb, s.coarse_distance)
    db.execute("DELETE FROM clusters")
    for lab in sorted(set(fine.tolist())):
        idx = [i for i, l in enumerate(fine) if l == lab]
        ids = [items[i][0] for i in idx]
        theme = Counter(int(coarse[i]) for i in idx).most_common(1)[0][0]
        if len(idx) >= 2:
            listing = "\n".join(f"[{items[i][0]}] {items[i][1].pain_summary}" for i in idx)
            lab_out = llm.parse(ClusterLabel, M2_CLUSTER_SYSTEM, listing, model=s.model_main)
            outliers = [o for o in lab_out.outlier_ids if o in ids]
            canonical, reason = lab_out.canonical_pain, lab_out.reason
        else:
            outliers, canonical, reason = [], items[idx[0]][1].pain_summary, "singleton"
        members = [i for i in ids if i not in outliers]
        if not members:
            continue
        db.execute("INSERT INTO clusters(cluster_id, theme_id, canonical_pain, member_ids, "
                   "outlier_ids, reason) VALUES (?,?,?,?,?,?)",
                   (f"C{lab:03d}", f"T{theme:02d}", canonical, json.dumps(members),
                    json.dumps(outliers), reason))
    return len(db.query("SELECT 1 FROM clusters"))
