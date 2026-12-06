"""Startup Validator web backend (plan section 3). Same-origin: the API and the web page
are served by one FastAPI app.

  uv run uvicorn app:create_app --factory --port 8000      (from m1_m5/)

Endpoints (plan's interface list, plus what the three layers need):
  POST /api/sessions                         start a session (returns the first question)
  GET  /api/sessions/{id}                    session state: profile, idea versions, reports
  POST /api/sessions/{id}/messages           answer -> profile or idea updated, next questions
  POST /api/sessions/{id}/documents          upload a business plan (PDF / DOCX / TXT / MD)
  PATCH /api/sessions/{id}/profile           edit profile fields directly
  POST /api/sessions/{id}/validate           start validation of the current idea version (task);
                                             collects evidence first when the database lacks it
  POST /api/sessions/{id}/pivot              M11 pivot direction (editable) -> new idea version, validated again
  GET  /api/tasks/{id}                       task status, per-stage results, collection and probe progress, report id
  GET  /api/reports/{id}                     report snapshot (JSON)
  GET  /api/reports/{id}/export              the same snapshot as a Markdown download
  GET  /api/reports/{id}/print               the report as a printable page (browser "Save as PDF")
  POST /api/m11/advice                       M11 kill / pivot advice on a report (package ../m11, same process)
  POST /api/sessions/{id}/confirm            lock the idea version + report for generation
  POST /api/generations                      M9 landing or M10 pitch from a confirmation
  GET  /api/generations/{id}                 generated content (latest or ?version=)
  PUT  /api/generations/{id}                 save edited copy as a new version
  GET  /api/generations/{id}/html            rendered landing page / browser slide deck
  POST /api/generations/{id}/signups         landing-page sign-up (would you use it?)
  GET  /api/generations/{id}/signups         sign-up counts for the evaluation
  GET  /api/usage                            LLM calls and tokens by purpose"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Literal

from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

import m6_m7
import m9_m10
from sv import pipeline
from sv11.api import make_router as m11_router
from sv11.config import Settings as M11Settings
from sv.config import Settings
from sv.db import Database
from sv.embed import Embedder
from sv.llm import LLM, StructureError
from sv.i18n import IDEA_PROMPT, IDEA_QUESTIONS, detect_lang
from sv.m1_idea import IDEA_FIELDS, extract_idea, pivot_idea
from sv.m1_profile import FIELDS as PROFILE_FIELDS
from sv.m1_document import DocumentError, extract_from_document, read_document
from sv.m1_profile import OPENING, QUESTIONS as PROFILE_QUESTIONS, missing_fields, next_questions
from sv.sessions import WORKSPACE_LOCK, Store

log = logging.getLogger("sv.api")
HERE = Path(__file__).resolve().parent
EVIDENCE_STAGES = ("extract", "cluster")          # shared and slow: only on request or first run
IDEA_STAGES = ("score", "idea_check", "match", "compete", "report")   # score is cheap (cached) and keeps
                                                                    # the score fields in step with the code


# ------------------------------------------------------------------ request bodies
class MessageIn(BaseModel):
    text: str = Field(min_length=1)
    about: Literal["auto", "profile", "idea"] = "auto"


class ProfileEdit(BaseModel):
    changes: dict


class ValidateIn(BaseModel):
    domain: str = ""
    refresh_evidence: bool = False    # also re-run M2 extract/cluster and M3 (slow, shared)
    top: int = Field(3, ge=1, le=5)
    auto_collect: bool | None = None  # fetch evidence when the database does not cover the idea
                                      # (None = the SV_AUTO_COLLECT setting, on by default)


PRINT_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>
@page{{size:A4;margin:16mm 14mm}}
body{{font:11pt/1.5 Georgia,"Times New Roman",serif;color:#1d1d1f;max-width:780px;margin:24px auto;padding:0 16px;background:#fff}}
h1{{font:600 20pt/1.2 system-ui,sans-serif;margin:0 0 4px}}h2{{font:600 13pt/1.3 system-ui,sans-serif;margin:22px 0 6px;
border-bottom:1px solid #ccc;padding-bottom:3px;break-after:avoid}}h3{{font:600 11.5pt system-ui,sans-serif;break-after:avoid}}
table{{border-collapse:collapse;font-size:9pt;margin:6px 0;width:100%;break-inside:avoid}}td,th{{border:1px solid #bbb;padding:3px 6px;
text-align:left;vertical-align:top}}th{{background:#f0f0f0}}a{{color:#1d4ed8;word-break:break-all}}
blockquote{{margin:6px 0;padding-left:10px;border-left:3px solid #ccc;color:#444}}li{{margin:2px 0}}
code{{font-size:9pt;background:#f3f3f3;padding:0 3px}}
@media print{{body{{margin:0;max-width:none}}a{{color:#1d1d1f}}}}
</style></head><body>{body}{script}</body></html>"""


class PivotIn(BaseModel):
    report_id: str                                     # the report M11 advised on
    direction: str = Field(min_length=5, max_length=400)   # M11 pivot_target, possibly edited by the founder
    quotes: list[str] = Field(default_factory=list, max_length=5)  # evidence behind the direction (context only)
    advice_id: str | None = None
    validate_now: bool = True


class ConfirmIn(BaseModel):
    report_id: str


class GenerateIn(BaseModel):
    confirmed_id: str
    kind: Literal["landing", "pitch"]
    regenerate: bool = False


class EditIn(BaseModel):
    content: dict


class SignupIn(BaseModel):
    email: str
    would_use: bool = True
    reason: str = ""


_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_app(settings: Settings | None = None, llm_client=None, m11_settings: M11Settings | None = None,
               m11_client=None) -> FastAPI:
    s = settings or Settings.from_env()
    db = Database(s.db_path)
    llm, emb, store = LLM(s, db, llm_client), Embedder(s, db), Store(db)
    app = FastAPI(title="Startup Validator", version="1.0")
    m11_s = m11_settings or M11Settings.from_env()
    app.include_router(m11_router(m11_s, m11_client))     # M11 (../m11): same server, same page
    # Validation runs on its own worker thread, so the HTTP request ends at once (202) and
    # clients poll /api/tasks/{id}. One worker: runs are serialised (shared workspace).
    app.state.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="validate")

    def need(obj, what: str):
        if obj is None:
            raise HTTPException(404, f"{what} not found")
        return obj

    def check_len(text: str):
        if len(text) > s.max_input_chars:
            raise HTTPException(413, f"input longer than {s.max_input_chars} characters")

    def llm_call(fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except StructureError as e:
            raise HTTPException(502, f"model output failed the schema twice: {e}") from e
        except RuntimeError as e:
            raise HTTPException(502, str(e)) from e

    def session_view(ses: dict) -> dict:
        return {**ses, "idea": store.current_idea(ses), "reports": store.list_reports(ses["id"]),
                "active_task": store.get_task(ses["active_task"]) if ses.get("active_task") else None}

    # ---------------------------------------------------------------- pages
    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(HERE / "static" / "index.html")

    @app.get("/api/health")
    def health():
        return {"ok": True, "model": s.model_main, "m11": {"enabled": m11_s.enabled, "model": m11_s.model,
                                                             "key_set": bool(m11_s.openai_api_key or m11_client)}}

    # ---------------------------------------------------------------- layer 1: conversation
    @app.post("/api/sessions", status_code=201)
    def create_session():
        ses = store.create_session(OPENING)
        return {"session_id": ses["id"], "questions": ses["pending"], "stage": ses["stage"]}

    @app.get("/api/sessions/{sid}")
    def get_session(sid: str):
        return session_view(need(store.get_session(sid), "session"))

    @app.post("/api/sessions/{sid}/messages")
    def message(sid: str, body: MessageIn):
        ses = need(store.get_session(sid), "session")
        check_len(body.text)
        if len(ses["transcript"]) >= 2 * s.max_messages_per_session:
            raise HTTPException(429, "message limit for this session reached")
        about = body.about if body.about != "auto" else ("idea" if ses["stage"] != "profile" else "profile")
        lang = ses["lang"] = detect_lang(body.text) or ses.get("lang", "en")   # questions follow the user
        q = " / ".join(ses["pending"]) or (OPENING if about == "profile" else IDEA_PROMPT[lang])
        if about == "profile":
            ses["transcript"] += [f"Q: {q}", f"A: {body.text}"]
            res = llm_call(pipeline.profile_step, llm, [x for x in ses["transcript"] if not x.startswith("EDIT")],
                           s.max_questions_per_round, lang)
            prof = dict(res["profile"])
            for f, v in (ses.get("doc_profile") or {}).items():   # keep document facts the
                if prof.get(f) in (None, "", []):                  # re-extraction left empty
                    prof[f] = v
            if ses.get("doc_profile"):        # gaps and questions follow the merged profile
                res["missing"] = missing_fields(prof)
                res["questions"] = next_questions(prof, s.max_questions_per_round, lang)
            res["profile"] = prof
            ses["profile"], ses["profile_missing"] = prof, res["missing"]
            ses["profile_rounds"] = ses.get("profile_rounds", 0) + 1
            done = not res["questions"] or ses["profile_rounds"] > s.max_followup_rounds
            ses["pending"] = [IDEA_PROMPT[lang]] if done and ses["stage"] == "profile" else (
                [] if done else res["questions"])
            if done and ses["stage"] == "profile":
                ses["stage"] = "idea"
            out = {"updated": "profile", "profile": res["profile"], "missing": res["missing"]}
        else:
            ses.setdefault("idea_log", []).extend([f"Q: {q}", f"A: {body.text}"])
            ext = llm_call(extract_idea, llm, "\n".join(ses["idea_log"]), lang)
            prev = store.current_idea(ses) or {f: None for f in IDEA_FIELDS}
            fields = {f: (ext.get(f) or prev.get(f)) for f in IDEA_FIELDS}
            if not ses["idea_versions"] or any(fields[f] != prev.get(f) for f in IDEA_FIELDS):
                ses["idea_versions"].append({**fields, "version": len(ses["idea_versions"]) + 1,
                                             "missing": [f for f in IDEA_FIELDS if not fields[f]],
                                             "note": body.text[:200]})
            idea = store.current_idea(ses)
            qs = ext.get("follow_up_questions", []) if idea["missing"] else []
            ses["pending"] = qs[:s.max_questions_per_round]
            ses["stage"] = "idea" if idea["missing"] else "ready"
            out = {"updated": "idea", "idea": idea}
        store.save_session(ses)
        return {**out, "questions": ses["pending"], "stage": ses["stage"]}

    @app.post("/api/sessions/{sid}/documents")
    async def upload_document(sid: str, file: UploadFile = File(...)):
        """Business plan as input. Every field taken from it has a verified quote; the rest
        is asked in the conversation. Document facts go into the transcripts, so later
        answers in the chat build on them instead of replacing them."""
        ses = need(store.get_session(sid), "session")
        data = await file.read()
        try:
            text = read_document(file.filename or "", data)
        except DocumentError as e:
            code = 415 if "unsupported" in str(e) else 413 if "larger" in str(e) else 422
            raise HTTPException(code, str(e)) from e
        res = llm_call(extract_from_document, llm, file.filename or "document", text)
        lang = ses["lang"] = detect_lang(text) or ses.get("lang", "en")      # questions follow the plan
        name = file.filename or "document"
        # profile: document values override, provenance kept in the transcript
        p = dict(ses.get("profile") or {f: None for f in PROFILE_FIELDS})
        for f in res["found"]:
            if f["field"] in PROFILE_FIELDS:
                ses["transcript"] += [f"Q: {PROFILE_QUESTIONS[f['field']]}",
                                      f"A (from document {name}): {f['quote']}"]
            else:
                ses.setdefault("idea_log", []).extend([f"Q: {IDEA_QUESTIONS['en'][f['field']]}",
                                                       f"A (from document {name}): {f['quote']}"])
        p.update(res["profile"])
        ses["doc_profile"] = {**(ses.get("doc_profile") or {}), **res["profile"]}
        ses["profile"], ses["profile_missing"] = p, missing_fields(p)
        # idea: a new version when the document changes anything
        prev = store.current_idea(ses) or {f: None for f in IDEA_FIELDS}
        fields = {f: res["idea"].get(f) or prev.get(f) for f in IDEA_FIELDS}
        if res["idea"] and (not ses["idea_versions"] or any(fields[f] != prev.get(f) for f in IDEA_FIELDS)):
            ses["idea_versions"].append({**fields, "version": len(ses["idea_versions"]) + 1,
                                         "missing": [f for f in IDEA_FIELDS if not fields[f]],
                                         "note": f"from document {name}"})
        idea = store.current_idea(ses)
        idea_missing = idea["missing"] if idea else list(IDEA_FIELDS)
        if ses["profile_missing"]:
            ses["stage"], ses["pending"] = "profile", next_questions(p, s.max_questions_per_round, lang)
        elif idea_missing:
            ses["stage"], ses["pending"] = "idea", [IDEA_QUESTIONS[lang][f] for f in idea_missing][:s.max_questions_per_round]
        else:
            ses["stage"], ses["pending"] = "ready", []
        ses.setdefault("documents", []).append(
            {"filename": name, "chars": res["chars"], "truncated": res["truncated"],
             "fields_found": [f["field"] for f in res["found"]], "fields_dropped": [f["field"] for f in res["dropped"]]})
        store.save_session(ses)
        return {"document": {k: res[k] for k in ("filename", "chars", "truncated")},
                "found": res["found"], "dropped": res["dropped"], "profile": p,
                "profile_missing": ses["profile_missing"], "idea": idea,
                "questions": ses["pending"], "stage": ses["stage"]}

    @app.patch("/api/sessions/{sid}/profile")
    def edit_profile(sid: str, body: ProfileEdit):
        ses = need(store.get_session(sid), "session")
        bad = [k for k in body.changes if k not in PROFILE_FIELDS]
        if bad:
            raise HTTPException(422, f"unknown profile field(s): {bad}; valid: {list(PROFILE_FIELDS)}")
        p = dict(ses.get("profile") or {f: None for f in PROFILE_FIELDS})
        p.update(body.changes)
        ses["profile"], ses["profile_missing"] = p, missing_fields(p)
        ses["transcript"] += [f"EDIT: {k} = {v!r}" for k, v in body.changes.items()]
        store.save_session(ses)
        return {"profile": p, "missing": ses["profile_missing"]}

    # ---------------------------------------------------------------- validation (task)
    def run_validation(task: dict, ses: dict, idea: dict, body: ValidateIn):
        task["status"] = "running"
        store.update_task(task)
        try:
            with WORKSPACE_LOCK:
                pipeline.save_profile_dict(db, emb, ses["profile"],
                                           [t for t in ses["transcript"] if not t.startswith("EDIT")],
                                           ses.get("profile_rounds", 0))
                pipeline.set_idea(db, None, note=f"{ses['id']} v{idea['version']}",
                                  **{f: idea[f] for f in IDEA_FIELDS if idea.get(f)})
                has_scores = bool(db.query("SELECT 1 FROM scores LIMIT 1"))
                stages = (EVIDENCE_STAGES if body.refresh_evidence or not has_scores else ()) + IDEA_STAGES
                auto = s.auto_collect if body.auto_collect is None else body.auto_collect

                def progress(info: dict) -> None:
                    task["stages"], task["current"] = info["stages"], info.get("current")
                    if "collect" in info:
                        task["collect"] = info["collect"]
                    if "probe" in info:
                        task["probe"] = info["probe"]
                    if "preview" in info:
                        task["preview"] = info["preview"]
                    store.update_task(task)

                res = pipeline.validate(llm, emb, db, s, body.domain, body.top, stages,
                                        auto_collect=auto, progress=progress)
                task["current"] = None
                task["stages"] = res["stages"]
                if res["ok"]:
                    rep = pipeline.report_json(db)
                    rep["idea"] = {**{f: idea.get(f) for f in IDEA_FIELDS}, "version": idea["version"]}
                    if idea.get("pivot_from"):
                        rep["idea"]["pivot_from"] = idea["pivot_from"]
                        rep["previous"] = previous_summary(idea["pivot_from"].get("report_id"))
                    md_path = next(x["result"]["path"] for x in res["stages"] if x["stage"] == "report")
                    md = Path(md_path).read_text(encoding="utf-8")
                    md = re.sub(r"for idea version \d+", f"for session {ses['id']}, idea version "
                                f"{idea['version']}", md, count=1)
                    if idea.get("pivot_from"):
                        md = md.replace("\n## Idea (M1)", "\n" + pivot_lines(idea["pivot_from"], rep.get("previous"))
                                        + "\n## Idea (M1)", 1)
                    task["report_id"] = store.save_report(ses["id"], idea["version"], rep, md)
            task["status"] = "done" if task["report_id"] else "failed"
            if not task["report_id"]:
                failed = next((x for x in task["stages"] if not x["ok"]), {})
                task["error"] = f"stage {failed.get('stage')} failed: {failed.get('error')}"
        except Exception as e:  # noqa: BLE001
            log.exception("validation failed")
            task.update(status="failed", error=str(e)[:500])
        store.update_task(task)
        fresh = store.get_session(ses["id"])
        fresh["active_task"] = None
        store.save_session(fresh)

    def start_validation(ses: dict, body: ValidateIn) -> dict:
        active = store.get_task(ses["active_task"]) if ses.get("active_task") else None
        if active and active["status"] in ("queued", "running"):
            return {"task": active, "duplicate": True}       # duplicate submission
        idea = store.current_idea(ses)
        if not ses.get("profile"):
            raise HTTPException(409, "no founder profile yet: answer the profile questions first")
        if not idea or not idea.get("problem"):
            raise HTTPException(409, "no idea problem yet: describe the idea first")
        if len(store.list_reports(ses["id"])) >= s.max_validations_per_session:
            raise HTTPException(429, "validation limit for this session reached")
        task = store.create_task(ses["id"], "validate")
        ses["active_task"] = task["id"]
        store.save_session(ses)
        app.state.executor.submit(run_validation, task, ses, idea, body)
        return {"task": task, "duplicate": False}

    def previous_summary(rid: str | None) -> dict | None:
        r = store.get_report(rid) if rid else None
        if not r:
            return None
        rep = r["report"]
        ic = rep.get("idea_check") or {}
        top = (rep.get("pains") or [{}])[0].get("fit") or {}
        return {"report_id": rid, "idea_version": r["idea_version"], "problem": (rep.get("idea") or {}).get("problem"),
                "verdict": ic.get("verdict"), "matched_authors": ic.get("matched_authors", 0),
                "top_pain": top.get("canonical_pain"), "top_combined": top.get("combined")}

    def pivot_lines(pf: dict, prev: dict | None) -> str:
        L = ["## Pivot", "",
             f"This idea version is a pivot of version {pf.get('version')} (report {pf.get('report_id')}), "
             f"towards the M11 direction: \"{pf.get('direction')}\".",
             f"What changed: {pf.get('changed') or '-'}"]
        if prev:
            L.append(f"Before the pivot: evidence check `{prev.get('verdict')}`, {prev.get('matched_authors', 0)} "
                     f"authors stated the problem; top pain \"{prev.get('top_pain') or '-'}\".")
        return "\n".join(L) + "\n"

    @app.post("/api/sessions/{sid}/validate", status_code=202)
    def validate(sid: str, body: ValidateIn):
        return start_validation(need(store.get_session(sid), "session"), body)

    @app.post("/api/sessions/{sid}/pivot", status_code=201)
    def pivot(sid: str, body: PivotIn):
        """One click on M11's pivot: the direction becomes a new idea version (problem = the
        direction; customer kept unless it names another; solution minimally adapted) and the
        new version is validated like any other, so its report can be compared with the old one."""
        ses = need(store.get_session(sid), "session")
        rep = store.get_report(body.report_id)
        if not rep or rep["session_id"] != sid:
            raise HTTPException(404, "report not found in this session")
        active = store.get_task(ses["active_task"]) if ses.get("active_task") else None
        if active and active["status"] in ("queued", "running"):
            raise HTTPException(409, "a validation is still running for this session")
        if body.validate_now and len(store.list_reports(sid)) >= s.max_validations_per_session:
            raise HTTPException(429, "validation limit for this session reached")
        base = next((v for v in ses["idea_versions"] if v["version"] == rep["idea_version"]), None)
        if base is None:
            raise HTTPException(409, "the report's idea version is missing")
        fields = pivot_idea(llm, base, body.direction, [q for q in body.quotes if q.strip()])
        version = len(ses["idea_versions"]) + 1
        new = {**{f: fields[f] for f in IDEA_FIELDS}, "version": version,
               "missing": [f for f in IDEA_FIELDS if not fields[f]],
               "note": f"pivot of v{base['version']} (M11 direction)",
               "pivot_from": {"version": base["version"], "report_id": rep["id"], "advice_id": body.advice_id,
                              "direction": " ".join(body.direction.split()), "changed": fields["changed"]}}
        ses["idea_versions"].append(new)
        ses["transcript"].append(f"PIVOT to v{version}: {new['pivot_from']['direction']}")
        ses["stage"], ses["pending"] = "ready", []
        store.save_session(ses)
        out = {"idea": new, "task": None}
        if body.validate_now:
            out["task"] = start_validation(ses, ValidateIn())["task"]
        return out

    @app.get("/api/tasks/{tid}")
    def get_task(tid: str):
        return need(store.get_task(tid), "task")

    # ---------------------------------------------------------------- layer 2: report and decision
    @app.get("/api/reports/{rid}")
    def get_report(rid: str):
        r = need(store.get_report(rid), "report")
        return {k: v for k, v in r.items() if k != "markdown"}

    @app.get("/api/reports/{rid}/export")
    def export_report(rid: str):
        r = need(store.get_report(rid), "report")
        return PlainTextResponse(r["markdown"], media_type="text/markdown; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="report_{rid}.md"'})

    @app.get("/api/reports/{rid}/print", response_class=HTMLResponse)
    def print_report(rid: str, auto: bool = True):
        """The Markdown report as a clean A4 page; opens the print dialog so it can be saved as PDF.
        Raw HTML in the Markdown is escaped (quotes come from public posts)."""
        import html as _html
        import markdown as md_lib
        r = need(store.get_report(rid), "report")
        body = md_lib.markdown(_html.escape(r["markdown"], quote=False), extensions=["tables", "sane_lists"])
        title = _html.escape(f"Startup Validator report {rid}")
        return HTMLResponse(PRINT_PAGE.format(title=title, body=body,
                                              script="<script>addEventListener('load',()=>print())</script>" if auto else ""))

    # ---------------------------------------------------------------- M6 / M7 (optional, ../m6_m7)
    def m67_html(markdown_text: str) -> str:
        import html as _html
        import markdown as md_lib
        return md_lib.markdown(_html.escape(markdown_text, quote=False), extensions=["tables", "sane_lists"])

    def m67_search(query: str, n: int = 8) -> list[dict]:
        from sv import m2_web as web
        return web.search_web(s, query, n)

    def m67_fetch(url: str) -> str | None:
        """Page text for the extractor (JSON answers, e.g. World Bank, are kept as they are)."""
        from bs4 import BeautifulSoup
        from sv import m2_web as web
        raw = web.fetch_html(url, delay=s.autocollect_web_delay)
        if not raw or raw.lstrip()[:1] in ("[", "{"):
            return raw
        soup = BeautifulSoup(raw, "html.parser")
        for t in soup(["script", "style", "noscript", "nav", "footer", "header"]):
            t.decompose()
        return " ".join(soup.get_text(" ").split())

    def business_model_for(rid: str, refresh: bool = False) -> dict:
        cached = db.get_json("meta", "key", f"m7:{rid}")
        if cached and not refresh:
            return cached
        r = need(store.get_report(rid), "report")
        out = llm_call(m6_m7.business_model, llm, r["report"])
        out["markdown"] = m6_m7.pricing_markdown(out)
        db.put_json("meta", "key", f"m7:{rid}", out)
        return out

    @app.post("/api/reports/{rid}/business-model")
    def business_model(rid: str, refresh: bool = False):
        """M7: price band from the M5 competitor quotes, the four models compared, a recommendation
        that uses the M3 payment signals, simple unit economics and the benchmark checks."""
        out = business_model_for(rid, refresh)
        return {**out, "html": m67_html(out["markdown"])}

    def run_market(task: dict, rid: str) -> None:
        task["status"] = "running"
        store.update_task(task)
        try:
            pricing = business_model_for(rid)
            r = store.get_report(rid)
            out = m6_m7.market_size(llm, r["report"], m67_search, m67_fetch, pricing)
            out["markdown"] = m6_m7.sizing_markdown(out)
            db.put_json("meta", "key", f"m6:{rid}", out)
            task.update(status="done", report_id=rid)
        except Exception as e:  # noqa: BLE001
            log.exception("market sizing failed")
            task.update(status="failed", error=str(e)[:500])
        store.update_task(task)

    @app.post("/api/reports/{rid}/market-size", status_code=202)
    def market_size(rid: str, refresh: bool = False):
        """M6: bottom-up TAM -> SAM -> SOM with a top-down cross-check. Searches and reads pages,
        so it runs on the worker; poll /api/tasks/{id}, then GET this report's market size."""
        r = need(store.get_report(rid), "report")
        if not refresh and db.get_json("meta", "key", f"m6:{rid}"):
            return {"task": None, "cached": True}
        task = store.create_task(r["session_id"], "market_size")
        app.state.executor.submit(run_market, task, rid)
        return {"task": task, "cached": False}

    @app.get("/api/reports/{rid}/market-size")
    def get_market_size(rid: str):
        need(store.get_report(rid), "report")
        out = need(db.get_json("meta", "key", f"m6:{rid}"), "market size")
        return {**out, "html": m67_html(out["markdown"])}

    @app.post("/api/sessions/{sid}/confirm", status_code=201)
    def confirm(sid: str, body: ConfirmIn):
        ses = need(store.get_session(sid), "session")
        r = need(store.get_report(body.report_id), "report")
        if r["session_id"] != sid:
            raise HTTPException(403, "report belongs to another session")
        idea = store.current_idea(ses)
        if not idea or r["idea_version"] != idea["version"]:
            raise HTTPException(409, f"report is for idea version {r['idea_version']} but the current idea is "
                                     f"version {idea and idea['version']}: validate the current idea first")
        conf = store.confirm(ses, r)
        ses["confirmed_id"] = conf["id"]
        store.save_session(ses)
        return conf

    # ---------------------------------------------------------------- layer 3: M9 / M10
    @app.post("/api/generations", status_code=201)
    def generate(body: GenerateIn):
        conf = need(store.get_confirmation(body.confirmed_id), "confirmation")
        existing = store.find_generation(conf["id"], body.kind)
        if existing and not body.regenerate:
            return existing
        if existing and existing["versions"] >= s.max_generations_per_asset:
            raise HTTPException(429, "generation limit for this asset reached; edit the copy instead")
        rep = store.get_report(conf["report_id"])["report"]
        content = llm_call(m9_m10.generate, llm, body.kind, conf, rep)
        return store.save_generation(conf["id"], body.kind, content, "model",
                                     existing["id"] if existing else None)

    @app.get("/api/generations/{gid}")
    def get_generation(gid: str, version: int | None = None):
        return need(store.get_generation(gid, version), "generation")

    @app.put("/api/generations/{gid}")
    def edit_generation(gid: str, body: EditIn):
        g = need(store.get_generation(gid), "generation")
        conf = store.get_confirmation(g["confirmed_id"])
        rep = store.get_report(conf["report_id"])["report"]
        try:
            content = m9_m10.validate_edit(g["kind"], body.content, rep)
        except Exception as e:  # noqa: BLE001  (pydantic ValidationError and friends)
            raise HTTPException(422, f"edited content does not match the {g['kind']} schema: {e}") from e
        return store.save_generation(g["confirmed_id"], g["kind"], content, "edit", gid)

    @app.get("/api/generations/{gid}/html", response_class=HTMLResponse)
    def render(gid: str, version: int | None = None):
        g = need(store.get_generation(gid, version), "generation")
        conf = store.get_confirmation(g["confirmed_id"])
        rep = store.get_report(conf["report_id"])["report"]
        if g["kind"] == "landing":
            return m9_m10.render_landing(g["content"], rep, gid)
        return m9_m10.render_pitch(g["content"], rep)

    @app.post("/api/generations/{gid}/signups", status_code=201)
    def signup(gid: str, body: SignupIn):
        g = need(store.get_generation(gid), "generation")
        if g["kind"] != "landing":
            raise HTTPException(400, "sign-ups are only for landing pages")
        if not _EMAIL.match(body.email) or len(body.reason) > 1000:
            raise HTTPException(422, "invalid email or reason too long")
        return {"id": store.add_signup(gid, body.email, body.would_use, body.reason)}

    @app.get("/api/generations/{gid}/signups")
    def signups(gid: str):
        need(store.get_generation(gid), "generation")
        return store.signup_stats(gid)

    @app.get("/api/usage")
    def usage():
        return db.query("SELECT purpose, COUNT(*) calls, SUM(cache_hit) cache_hits, SUM(1-ok) failed, "
                        "SUM(prompt_tokens) prompt_tokens, SUM(completion_tokens) completion_tokens "
                        "FROM llm_usage GROUP BY purpose ORDER BY purpose")

    return app

