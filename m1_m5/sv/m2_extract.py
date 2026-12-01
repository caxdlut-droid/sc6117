"""M2 extraction: screen (small model) -> extract (main model, workflow 4.1) -> quote check.

Status of each raw post after this step:
  screened_out         dropped by the noise filter (no concrete frustration in the domain)
  not_pain_point       extractor says it is not a pain point
  quote_not_in_source  quote is not a substring of the post -> dropped (hard rule)
  structure_error      model output failed the schema twice -> for manual review
  error                API failure (re-run `extract` to retry)
  duplicate            same text (after normalisation) as an earlier post, e.g. a
                       cross-post or a review copied to both stores -> not counted twice
  accepted             kept for clustering
"""
from __future__ import annotations

import json
import logging
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .config import Settings
from .db import Database
from .llm import LLM, StructureError
from .prompts import M2_EXTRACT_SYSTEM, M2_SCREEN_SYSTEM, M2_USER_TEMPLATE
from .schemas import PainExtraction, PainScreen
from .textutil import norm, quote_ok, sha256_tag

log = logging.getLogger(__name__)


def user_prompt(post: dict, domain: str) -> str:
    return M2_USER_TEMPLATE.format(domain_keywords=domain or "any", platform=post["platform"],
                                   post_text=post["post_text"][:6000])


def build_record(post: dict, extraction: dict | None, verified: bool) -> dict:
    """Stored record (workflow 4.1): metadata from the source, extraction from the LLM."""
    return {"item_id": post["item_id"], "source_url": post["source_url"], "platform": post["platform"],
            "post_date": (post["post_date"] or "")[:10] or None,
            "author_id_hash": post["author_id_hash"], "post_text_hash": post["post_text_hash"],
            "extraction": extraction, "quote_verified": verified}


def process_post(llm: LLM, s: Settings, post: dict, domain: str) -> dict:
    row = {"item_id": post["item_id"], "status": "", "is_pain_point": 0, "quote_verified": 0,
           "record": None, "error": ""}
    prompt = user_prompt(post, domain)
    try:
        if not llm.json(PainScreen, M2_SCREEN_SYSTEM, prompt, model=s.model_mini,
                        purpose="m2_screen").keep:
            row["status"] = "screened_out"
            return row
        ext = llm.json(PainExtraction, M2_EXTRACT_SYSTEM, prompt, model=s.model_main,
                       purpose="m2_extract")
    except StructureError as e:
        row.update(status="structure_error", error=str(e)[:500])
        return row
    except Exception as e:  # noqa: BLE001
        row.update(status="error", error=str(e)[:500])
        return row
    ok = ext.is_pain_point and quote_ok(post["post_text"], ext.quote)
    row["is_pain_point"] = int(ext.is_pain_point)
    row["quote_verified"] = int(ok)
    row["record"] = json.dumps(build_record(post, ext.model_dump(), ok), ensure_ascii=False)
    if not ext.is_pain_point:
        row["status"] = "not_pain_point"
    elif not ok:
        row["status"] = "quote_not_in_source"
    else:
        row["status"] = "accepted"
    return row


def run_extraction(llm: LLM, db: Database, s: Settings, domain: str = "",
                   limit: int | None = None, retry_errors: bool = True, redo: bool = False) -> dict:
    """Processes posts not yet processed (and, by default, earlier API errors).
    redo=True reprocesses every post, e.g. after a prompt change; unchanged LLM calls
    are served from the cache, so only calls whose prompt changed cost anything."""
    if redo:
        db.execute("DELETE FROM pain_items")
    skip = "status != 'error'" if retry_errors else "1=1"
    sql = (f"SELECT * FROM raw_posts WHERE item_id NOT IN (SELECT item_id FROM pain_items WHERE {skip}) "
           "ORDER BY item_id")
    todo = db.query(sql + (f" LIMIT {int(limit)}" if limit else ""))
    dups = duplicate_ids(db)
    results = [{"item_id": p["item_id"], "status": "duplicate", "is_pain_point": 0, "quote_verified": 0,
                "record": None, "error": f"same text as {dups[p['item_id']]}"}
               for p in todo if p["item_id"] in dups]
    todo = [p for p in todo if p["item_id"] not in dups]
    log.info("extracting %d posts (%d duplicates skipped)", len(todo), len(results))
    with ThreadPoolExecutor(max_workers=s.workers) as ex:
        results += list(ex.map(lambda p: process_post(llm, s, p, domain), todo))
    for r in results:
        db.execute("INSERT OR REPLACE INTO pain_items(item_id, status, is_pain_point, quote_verified, "
                   "record, error) VALUES (?,?,?,?,?,?)",
                   (r["item_id"], r["status"], r["is_pain_point"], r["quote_verified"],
                    r["record"], r["error"]))
    return dict(Counter(r["status"] for r in results))


def duplicate_ids(db: Database) -> dict[str, str]:
    """item_id -> item_id of the first post (by id) with the same normalised text."""
    first: dict[str, str] = {}
    dups: dict[str, str] = {}
    for r in db.query("SELECT item_id, post_text FROM raw_posts ORDER BY item_id"):
        h = sha256_tag(norm(r["post_text"] or ""))
        if h in first:
            dups[r["item_id"]] = first[h]
        else:
            first[h] = r["item_id"]
    return dups


def accepted_items(db: Database) -> list[dict]:
    """Records of accepted pain items (each has extraction + source metadata)."""
    return [json.loads(r["record"]) for r in
            db.query("SELECT record FROM pain_items WHERE status='accepted' ORDER BY item_id")]
