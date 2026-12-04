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
  GET  /api/tasks/{id}                       task status, per-stage results, collection progress, report id
  GET  /api/reports/{id}                     report snapshot (JSON)
  GET  /api/reports/{id}/export              the same snapshot as a Markdown download
  POST /api/reports/{id}/advice              M11 Kill / Pivot advice (optional feature)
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

import m9_m10
from sv import deliverables as dv, pipeline
from sv.config import Settings
from sv.db import Database
from sv.embed import Embedder
from sv.llm import LLM, StructureError
from sv.i18n import IDEA_PROMPT, IDEA_QUESTIONS, detect_lang
from sv.m1_idea import IDEA_FIELDS, extract_idea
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


def create_app(settings: Settings | None = None, llm_client=None) -> FastAPI:
    s = settings or Settings.from_env()
    db = Database(s.db_path)
    llm, emb, store = LLM(s, db, llm_client), Embedder(s, db), Store(db)
    app = FastAPI(title="Startup Validator", version="1.0")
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
        return {"ok": True, "m11_enabled": s.m11_enabled, "model": s.model_main}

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
                    store.update_task(task)

                res = pipeline.validate(llm, emb, db, s, body.domain, body.top, stages,
                                        auto_collect=auto, progress=progress)
                task["current"] = None
                task["stages"] = res["stages"]
                if res["ok"]:
                    rep = pipeline.report_json(db)
                    rep["idea"] = {**{f: idea.get(f) for f in IDEA_FIELDS}, "version": idea["version"]}
                    md_path = next(x["result"]["path"] for x in res["stages"] if x["stage"] == "report")
                    md = Path(md_path).read_text(encoding="utf-8")
                    md = re.sub(r"for idea version \d+", f"for session {ses['id']}, idea version "
                                f"{idea['version']}", md, count=1)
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

    @app.post("/api/sessions/{sid}/validate", status_code=202)
    def validate(sid: str, body: ValidateIn):
        ses = need(store.get_session(sid), "session")
        active = store.get_task(ses["active_task"]) if ses.get("active_task") else None
        if active and active["status"] in ("queued", "running"):
            return {"task": active, "duplicate": True}       # duplicate submission
        idea = store.current_idea(ses)
        if not ses.get("profile"):
            raise HTTPException(409, "no founder profile yet: answer the profile questions first")
        if not idea or not idea.get("problem"):
            raise HTTPException(409, "no idea problem yet: describe the idea first")
        if len(store.list_reports(sid)) >= s.max_validations_per_session:
            raise HTTPException(429, "validation limit for this session reached")
        task = store.create_task(sid, "validate")
        ses["active_task"] = task["id"]
        store.save_session(ses)
        app.state.executor.submit(run_validation, task, ses, idea, body)
        return {"task": task, "duplicate": False}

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

    @app.post("/api/reports/{rid}/advice")
    def advice(rid: str, refresh: bool = False):
        if not s.m11_enabled:
            raise HTTPException(404, "M11 advice is switched off (SV_M11_ENABLED=0); save / continue / "
                                     "stop are unaffected")
        r = need(store.get_report(rid), "report")
        if not refresh and (cached := store.get_advice(rid)):
            return cached
        return store.save_advice(rid, {"report_id": rid, **llm_call(dv.advise, llm, r["report"])})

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

