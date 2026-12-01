"""Service layer for the backend (plan section 3): plain functions that take and return
JSON-ready dicts, so a FastAPI route can call them directly. The CLI (run.py) uses the
same functions.

  profile_step(llm, transcript)          -> {"profile", "questions"}   (one interview turn)
  save_profile_dict(...) / edit_profile  -> stored profile
  set_idea(db, llm, text=..., **fields)  -> new IdeaVersion
  validate(llm, emb, db, s, ...)         -> runs M2 extract -> M5 + report, per-stage status
  report_json(db)                        -> everything the report shows, as data"""
from __future__ import annotations

import logging
import time

from .config import Settings
from .db import Database
from .embed import Embedder
from .llm import LLM

log = logging.getLogger(__name__)


def profile_step(llm: LLM, transcript: list[str], limit: int = 3, lang: str = "en") -> dict:
    from .m1_profile import interview_step, missing_fields
    p, qs = interview_step(llm, transcript, limit, lang)
    return {"profile": p, "missing": missing_fields(p), "questions": qs}


def save_profile_dict(db: Database, emb: Embedder, profile: dict, transcript: list[str],
                      rounds: int = 0) -> dict:
    from .m1_profile import save_profile
    return save_profile(db, emb, profile, transcript, rounds)


def edit_profile(db: Database, emb: Embedder, changes: dict) -> dict:
    from .m1_profile import update_profile
    return update_profile(db, emb, changes)


def set_idea(db: Database, llm: LLM | None = None, text: str = "", note: str = "", **fields) -> dict:
    """Free text is parsed by the LLM (only what was said); explicit fields override it."""
    from .m1_idea import extract_idea, save_idea
    changes, questions = {}, []
    if text.strip():
        if llm is None:
            raise ValueError("free-text idea needs an LLM")
        ext = extract_idea(llm, text)
        questions = ext.pop("follow_up_questions", [])
        changes.update({k: v for k, v in ext.items() if v})
    changes.update({k: v for k, v in fields.items() if v})
    idea = save_idea(db, changes, note=note or text[:200])
    return {**idea, "questions": questions}


STAGES = ("extract", "cluster", "score", "idea_check", "match", "compete", "report")


def validate(llm: LLM, emb: Embedder, db: Database, s: Settings, domain: str = "",
             top: int = 3, stages: tuple[str, ...] = STAGES) -> dict:
    """Runs the M2-M5 stages in order. A failed stage stops the run (later stages depend on
    it); the result says which stage failed and why, and what already succeeded is kept."""
    from .m1_idea import idea_check
    from .m2_cluster import run_clustering
    from .m2_extract import run_extraction
    from .m3_score import run_annotation, run_scoring
    from .m4_fit import run_fit
    from .m5_competitors import run_competitors
    from .report import build_report

    steps = {
        "extract": lambda: run_extraction(llm, db, s, domain),
        "cluster": lambda: run_clustering(llm, emb, db, s),
        "score": lambda: {**run_annotation(llm, db, s), "clusters_scored": len(run_scoring(db, s))},
        "idea_check": lambda: {k: v for k, v in idea_check(emb, db, s, llm).items() if k != "nearest"},
        "match": lambda: {"assessed": len(run_fit(llm, emb, db, s))},
        "compete": lambda: {"scanned": [x["cluster_id"] for x in run_competitors(llm, db, s, top)]},
        "report": lambda: {"path": build_report(db)},
    }
    out = {"stages": [], "ok": True}
    for name in stages:
        t0 = time.time()
        try:
            res = steps[name]()
            out["stages"].append({"stage": name, "ok": True, "seconds": round(time.time() - t0, 1),
                                  "result": res})
        except (Exception, SystemExit) as e:  # noqa: BLE001
            log.exception("stage %s failed", name)
            out["stages"].append({"stage": name, "ok": False, "seconds": round(time.time() - t0, 1),
                                  "error": str(e)[:500]})
            out["ok"] = False
            break
    return out


def report_json(db: Database) -> dict:
    """The report as data: idea, profile, funnel, idea check and each selected pain with its
    scores, fit, competitors and counter-evidence. Every evidence row keeps id, quote, link,
    platform and date."""
    from .m1_idea import latest_idea
    from .m1_profile import load_profile
    from .m4_fit import load_fits
    from .m5_competitors import load_scan
    from .report import counter_evidence, traceability
    try:
        prof, _ = load_profile(db)
        prof = {k: v for k, v in prof.items() if k != "transcript"}
    except SystemExit:
        prof = None
    ideas = []
    for f in load_fits(db, selected_only=True):
        sc = db.get_json("scores", "cluster_id", f["cluster_id"]) or {}
        scan, comps = load_scan(db, f["cluster_id"])
        ideas.append({"fit": f, "score": sc, "competitor_scan": scan, "competitors": comps,
                      "counter_evidence": counter_evidence(f, sc, scan)})
    return {"idea": latest_idea(db), "profile": prof, "traceability": traceability(db),
            "idea_check": db.get_json("meta", "key", "idea_check"),
            "sensitivity": db.get_json("meta", "key", "m3_sensitivity"), "pains": ideas,
            "usage": db.query("SELECT purpose, COUNT(*) calls, SUM(cache_hit) cache_hits, "
                              "SUM(prompt_tokens) prompt_tokens, SUM(completion_tokens) completion_tokens "
                              "FROM llm_usage GROUP BY purpose ORDER BY purpose")}


def apply_document(llm: LLM, emb: Embedder, db: Database, filename: str, data: bytes) -> dict:
    """CLI / single-workspace use of a business plan: read it, keep only fields with a
    verified quote, merge them into the saved profile and create a new idea version."""
    from .m1_document import extract_from_document, read_document
    from .m1_profile import FIELDS, load_profile, missing_fields, save_profile
    res = extract_from_document(llm, filename, read_document(filename, data))
    try:
        prof, _ = load_profile(db)
    except SystemExit:
        prof = {}
    p = {f: prof.get(f) for f in FIELDS}
    p.update(res["profile"])
    transcript = list(prof.get("transcript") or [])
    transcript += [f"A (from document {filename}): {f['quote']}" for f in res["found"] if f["field"] in FIELDS]
    saved = save_profile(db, emb, p, transcript, prof.get("follow_up_rounds", 0))
    idea = set_idea(db, None, note=f"from document {filename}", **res["idea"]) if res["idea"] else None
    return {**{k: res[k] for k in ("filename", "chars", "truncated", "found", "dropped")},
            "profile_missing": missing_fields(saved), "idea": idea}
