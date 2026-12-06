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
from collections.abc import Callable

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


LLM_HINTS = (("Insufficient Balance", "DeepSeek account balance is insufficient (HTTP 402): top up the account, "
                                       "then validate again; finished stages and collected posts are kept. "
                                       "DeepSeek 余额不足，请充值后重新验证，已完成的阶段和已采集的数据会保留。"),
             ("Authentication Fails", "DeepSeek rejected the API key (HTTP 401): check DEEPSEEK_API_KEY. "
                                      "DeepSeek API key 无效，请检查 DEEPSEEK_API_KEY。"))


def explain_llm_error(err: str) -> str:
    """Puts a plain explanation in front of known DeepSeek account errors."""
    for needle, hint in LLM_HINTS:
        if needle.lower() in err.lower():
            return f"{hint} ({err})"
    return err


def preview(db: Database, top: int = 5) -> dict:
    """What is already known while the validation runs (shown in the task before the report):
    accepted pain items, the top pains by evidence score with one verified quote each, and the
    idea check. Numbers come from the stored stage results, nothing is estimated."""
    from .m2_extract import accepted_items
    from .m3_score import load_scores
    pains = []
    for sc in load_scores(db)[:top]:
        ev = (sc.get("evidence") or [{}])[0]
        pains.append({"cluster_id": sc["cluster_id"], "canonical_pain": sc["canonical_pain"],
                      "n_authors": sc["n_authors"], "n_platforms": sc["n_platforms"],
                      "evidence_score": sc["evidence_score"], "emotion": sc["scores"]["emotion"],
                      "flags": sc.get("flags") or [], "quote": ev.get("quote"), "source_url": ev.get("source_url")})
    ic = db.get_json("meta", "key", "idea_check") or {}
    return {"accepted": len(accepted_items(db)), "pains": pains,
            "idea_check": {k: ic.get(k) for k in ("verdict", "matched_cluster_ids", "matched_authors")} if ic else None}


STAGES = ("extract", "cluster", "score", "idea_check", "match", "compete", "report")
NEEDS_EVIDENCE = ("cluster", "score", "match", "compete")   # skipped when there is no accepted pain item


def validate(llm: LLM, emb: Embedder, db: Database, s: Settings, domain: str = "",
             top: int = 3, stages: tuple[str, ...] = STAGES, auto_collect: bool = False,
             progress: Callable[[dict], None] | None = None) -> dict:
    """Runs the M2-M5 stages in order. A failed stage stops the run (later stages depend on
    it); the result says which stage failed and why, and what already succeeded is kept.

    auto_collect=True adds the "collect" stage when the database does not cover the idea:
      - database empty -> collect first;
      - otherwise the evidence stages run and the idea check decides: "supported" -> go on;
        anything else -> collect, then extract, cluster, score and idea check again (once).
    When even after collecting there is no accepted pain item, the stages that need evidence
    are skipped (not failed) and the report says that evidence coverage is insufficient.

    With auto_collect and s.probe, the final idea check is followed by the agent step
    (m2_probe): "probe" asks at most s.probe_max_questions open questions and fetches posts
    for each; when anything new was saved, extract, cluster, score and the idea check run
    again; "probe_answer" then answers each question from its own accepted items. Match,
    compete and the report use the evidence after the probe.
    progress(info) is called when a stage starts and during collection."""
    from .m1_idea import idea_check, latest_idea
    from .m2_autocollect import auto_collect as run_auto_collect, mark_covered
    from .m2_cluster import run_clustering
    from .m2_extract import accepted_items, run_extraction
    from .m2_probe import answer_probes, run_probes
    from .m3_score import run_annotation, run_scoring
    from .m4_fit import run_fit
    from .m5_competitors import run_competitors
    from .report import build_report

    out = {"stages": [], "ok": True}
    ctx = {"domain": domain, "collected": False, "reason": "", "probed": False}

    def emit(**kw) -> None:
        if progress:
            progress({"stages": list(out["stages"]), **kw})

    def collect():
        res = run_auto_collect(llm, db, s, latest_idea(db) or {}, ctx["reason"],
                               lambda info: emit(current="collect", collect=info))
        ctx["collected"] = True
        ctx["domain"] = ctx["domain"] or res.get("domain", "")
        return res

    steps = {
        "collect": collect,
        "extract": lambda: run_extraction(llm, db, s, ctx["domain"]),
        "cluster": lambda: run_clustering(llm, emb, db, s),
        "score": lambda: {**run_annotation(llm, db, s), "clusters_scored": len(run_scoring(db, s))},
        "idea_check": lambda: {k: v for k, v in idea_check(emb, db, s, llm).items() if k != "nearest"},
        "match": lambda: {"assessed": len(run_fit(llm, emb, db, s))},
        "compete": lambda: {"scanned": [x["cluster_id"] for x in run_competitors(llm, db, s, top)]},
        "report": lambda: {"path": build_report(db)},
        "probe": lambda: run_probes(llm, db, s, lambda info: emit(current="probe", probe=info)),
        "probe_answer": lambda: answer_probes(llm, db, s),
    }
    RERUN = ["extract", "cluster", "score", "idea_check"]
    queue = list(stages)
    if auto_collect:
        db.execute("DELETE FROM meta WHERE key IN ('evidence_coverage', 'probes')")
        if not db.query("SELECT 1 FROM raw_posts LIMIT 1"):
            ctx["reason"] = "database empty"
            queue = ["collect", "extract", "cluster"] + [x for x in queue if x not in ("extract", "cluster")]
    no_evidence = False
    while queue:
        name = queue.pop(0)
        if no_evidence and name in NEEDS_EVIDENCE:
            out["stages"].append({"stage": name, "ok": True, "skipped": True, "seconds": 0.0,
                                  "result": {"reason": "no accepted pain items (evidence coverage insufficient)"}})
            continue
        emit(current=name)
        t0 = time.time()
        try:
            res = steps[name]()
        except (Exception, SystemExit) as e:  # noqa: BLE001
            log.exception("stage %s failed", name)
            out["stages"].append({"stage": name, "ok": False, "seconds": round(time.time() - t0, 1),
                                  "error": explain_llm_error(str(e))[:500]})
            out["ok"] = False
            break
        out["stages"].append({"stage": name, "ok": True, "seconds": round(time.time() - t0, 1), "result": res})
        if name in ("extract", "score", "idea_check", "match"):
            try:
                emit(current=None, preview=preview(db))     # intermediate results, before the report
            except Exception:  # noqa: BLE001  (a preview must never stop the run)
                log.exception("preview failed")
        if not auto_collect:
            continue
        if name == "extract" and not accepted_items(db):
            if not ctx["collected"]:
                ctx["reason"] = "no accepted pain items in the database"
                queue = ["collect", "extract"] + queue
            else:
                no_evidence = True
        elif name == "idea_check" and not ctx["collected"] and not ctx["probed"] and not no_evidence:
            if res.get("verdict") == "supported":
                mark_covered(db, latest_idea(db) or {}, res["verdict"])
            else:
                ctx["reason"] = f"idea check: {res.get('verdict')}"
                queue = ["collect", "extract", "cluster", "score", "idea_check"] + queue
        elif name == "idea_check" and ctx["collected"] and not ctx["probed"]:
            cov = db.get_json("meta", "key", "evidence_coverage")
            if cov:
                cov["verdict_after"] = res.get("verdict")
                db.put_json("meta", "key", "evidence_coverage", cov)
        if name == "idea_check" and s.probe and not ctx["probed"] and not no_evidence and "idea_check" not in queue:
            ctx["probed"] = True            # the final idea check of the first pass: ask what is unknown
            queue = ["probe"] + RERUN + ["probe_answer"] + queue
        elif name == "probe" and not res.get("new_posts"):
            queue = [x for x in queue[:len(RERUN)] if x not in RERUN] + queue[len(RERUN):]   # nothing new
    emit(current=None)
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
    from .m3_score import load_scores
    ic = db.get_json("meta", "key", "idea_check") or {}
    matched = set(ic.get("matched_cluster_ids") or [])
    pain_map = [{"cluster_id": sc["cluster_id"], "canonical_pain": sc["canonical_pain"], "n_authors": sc["n_authors"],
                 "n_platforms": sc["n_platforms"], "emotion": sc["scores"]["emotion"],
                 "evidence_score": sc["evidence_score"], "matches_idea": sc["cluster_id"] in matched}
                for i, sc in enumerate(load_scores(db)) if i < 20 or sc["cluster_id"] in matched]   # top 20 + the idea's own
    return {"idea": latest_idea(db), "profile": prof, "traceability": traceability(db), "pain_map": pain_map,
            "idea_check": db.get_json("meta", "key", "idea_check"),
            "evidence_coverage": db.get_json("meta", "key", "evidence_coverage"),
            "probes": db.get_json("meta", "key", "probes"),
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
