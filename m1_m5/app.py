"""Startup Validator web backend (plan section 3). Same-origin: the API and the web page
are served by one FastAPI app.

  uv run uvicorn app:create_app --factory --port 8000      (from m1_m5/)

Accounts (SV_AUTH=1, the default from the environment): every route below needs a login
(HttpOnly cookie or "Authorization: Bearer <token>") and works on that user's own workspace
(sv/workspaces.py); another user's ids answer 404. Public: /, /api/health, /api/auth/*, and a
generated page with its sign-up form (/api/generations/{id}/html, POST .../signups).
SV_AUTH=0: one local user, no login, the CLI's database.

Endpoints (plan's interface list, plus what the three layers need):
  POST /api/auth/register, /login, /logout   account (e-mail + password, optional invite code)
  GET  /api/me                               the user, today's usage and the daily limits
  GET  /api/sessions                         this account's sessions (History)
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

import base64
import json
import os
import logging
import re
from pathlib import Path
from typing import Literal

from concurrent.futures import ThreadPoolExecutor

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

import m6_m7
import m9_m10
from m9_m10.style import LANDING_ART_DIRECTION
from m9_m10.hero import hero_prompt
from sv import pipeline
from sv11.api import make_router as m11_router
from sv11.config import Settings as M11Settings
from sv.config import Settings
from sv.m9_image import generate_hero_image
from sv.accounts import LOCAL_USER, AccountError, Accounts
from sv.llm import BudgetExceeded, StructureError
from sv.i18n import IDEA_PROMPT, IDEA_QUESTIONS, detect_lang
from sv.m1_idea import IDEA_FIELDS, extract_idea, pivot_idea
from sv.m1_profile import FIELDS as PROFILE_FIELDS
from sv.m1_document import DocumentError, extract_from_document, read_document
from sv.m1_profile import OPENING, QUESTIONS as PROFILE_QUESTIONS, missing_fields, next_questions
from sv.workspaces import Workspace, Workspaces, accounts_path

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


class AuthIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)
    code: str = ""                     # invite code when SV_SIGNUP_CODE is set


class SignupIn(BaseModel):
    email: str
    would_use: bool = True
    reason: str = ""


_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_app(settings: Settings | None = None, llm_client=None, m11_settings: M11Settings | None = None,
               m11_client=None) -> FastAPI:
    s = settings or Settings.from_env()
    accounts = Accounts(accounts_path(s))
    spaces = Workspaces(s, llm_client)
    app = FastAPI(title="Startup Validator", version="1.1")
    m11_s = m11_settings or M11Settings.from_env()
    COOKIE = "sv_token"

    # ---------------------------------------------------------------- who is calling
    def token_of(request: Request) -> str | None:
        auth = request.headers.get("authorization", "")
        return auth[7:].strip() if auth.lower().startswith("bearer ") else request.cookies.get(COOKIE)

    def current_user(request: Request) -> dict:
        if not s.auth:
            return LOCAL_USER
        user = accounts.user_for_token(token_of(request))
        if user is None:
            raise HTTPException(401, "log in first")
        return user

    def current_ws(user: dict = Depends(current_user)) -> Workspace:
        return spaces.get(user["id"])

    def advice_quota(request: Request, user: dict = Depends(current_user)) -> None:
        """M11 calls OpenAI three times per advice: counted per user per day."""
        if request.method == "POST" and request.url.path.endswith("/advice"):
            if s.user_daily_advice and accounts.events_today(user["id"], "advice") >= s.user_daily_advice:
                raise HTTPException(429, f"daily limit of {s.user_daily_advice} M11 advice requests reached; "
                                         "it resets at 00:00 UTC")
            accounts.add_event(user["id"], "advice")

    m11 = m11_router(m11_s, m11_client)                    # M11 (../m11): same server, same page
    app.include_router(m11, dependencies=[Depends(advice_quota)])
    # Background tasks (validation, market sizing) run on a pool, so the HTTP request ends at once
    # (202) and clients poll /api/tasks/{id}. Different users run in parallel; one user's runs are
    # serialised by that user's workspace lock. Every task is also listed in accounts.jobs.
    app.state.executor = ThreadPoolExecutor(max_workers=max(1, s.task_workers), thread_name_prefix="task")
    app.state.accounts, app.state.spaces = accounts, spaces

    def submit(ws: Workspace, task: dict, fn, *args) -> None:
        accounts.add_job(task["id"], ws.user_id, task["kind"])

        def job():
            accounts.set_job(task["id"], "running")
            try:
                fn(ws, *args)
            finally:
                accounts.set_job(task["id"], (ws.store.get_task(task["id"]) or {}).get("status", "failed"))
        app.state.executor.submit(job)

    def recover_interrupted() -> int:
        """A restart kills running tasks: mark them failed (with the reason) and free the session,
        so the page shows what happened and the founder can start the run again."""
        n = 0
        for j in accounts.unfinished_jobs():
            try:
                ws = spaces.get(j["user_id"])
                task = ws.store.get_task(j["task_id"])
                if task and task["status"] in ("queued", "running"):
                    task.update(status="failed", current=None,
                                error="interrupted by a server restart; start it again")
                    ws.store.update_task(task)
                    ses = ws.store.get_session(task["session_id"])
                    if ses and ses.get("active_task") == task["id"]:
                        ses["active_task"] = None
                        ws.store.save_session(ses)
                    n += 1
            except Exception:  # noqa: BLE001
                log.exception("could not recover task %s", j["task_id"])
            accounts.set_job(j["task_id"], "failed")
        if n:
            log.warning("marked %d interrupted task(s) as failed", n)
        return n

    app.state.recovered = recover_interrupted()
    if not s.auth:
        log.warning("SV_AUTH=0: single local user, no login. Do not expose this server to other people.")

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
        except BudgetExceeded as e:
            raise HTTPException(429, str(e)) from e
        except RuntimeError as e:
            raise HTTPException(502, str(e)) from e

    def session_view(ws: Workspace, ses: dict) -> dict:
        return {**ses, "idea": ws.store.current_idea(ses), "reports": ws.store.list_reports(ses["id"]),
                "active_task": ws.store.get_task(ses["active_task"]) if ses.get("active_task") else None}

    # ---------------------------------------------------------------- pages
    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(HERE / "static" / "index.html")

    @app.get("/api/health")
    def health():
        return {"ok": True, "model": s.model_main, "m11": {"enabled": m11_s.enabled, "model": m11_s.model,
                                                             "key_set": bool(m11_s.openai_api_key or m11_client)}}

    # ---------------------------------------------------------------- accounts
    def set_login(resp: Response, user: dict) -> dict:
        token = accounts.new_token(user["id"], s.token_days)
        resp.set_cookie(COOKIE, token, max_age=s.token_days * 86400, httponly=True, samesite="lax",
                        secure=s.secure_cookies, path="/")
        return {"user": user, "token": token}

    @app.post("/api/auth/register", status_code=201)
    def register(body: AuthIn, response: Response):
        if not s.auth:
            raise HTTPException(400, "accounts are off (SV_AUTH=0): this server has one local user")
        if s.signup_code and body.code != s.signup_code:
            raise HTTPException(403, "a valid invite code is needed to sign up")
        try:
            user = accounts.register(body.email, body.password)
        except AccountError as e:
            raise HTTPException(e.status, str(e)) from e
        return set_login(response, user)

    @app.post("/api/auth/login")
    def login(body: AuthIn, response: Response):
        if not s.auth:
            raise HTTPException(400, "accounts are off (SV_AUTH=0): this server has one local user")
        try:
            user = accounts.login(body.email, body.password)
        except AccountError as e:
            raise HTTPException(e.status, str(e)) from e
        return set_login(response, user)

    @app.post("/api/auth/logout")
    def logout(request: Request, response: Response):
        accounts.logout(token_of(request))
        response.delete_cookie(COOKIE, path="/")
        return {"ok": True}

    @app.get("/api/me")
    def me(user: dict = Depends(current_user)):
        ws = spaces.get(user["id"])
        return {"user": user, "auth": s.auth, "signup_code_required": bool(s.signup_code),
                "today": {"tokens": ws.tokens_today(), "validations": accounts.jobs_today(user["id"], "validate"),
                          "advice": accounts.events_today(user["id"], "advice")},
                "limits": {"tokens": s.user_daily_tokens, "validations": s.user_daily_validations,
                           "advice": s.user_daily_advice}}

    @app.get("/api/auth/config")
    def auth_config():
        """Public: what the login screen needs to show."""
        return {"auth": s.auth, "signup_code_required": bool(s.signup_code)}

    # ---------------------------------------------------------------- layer 1: conversation
    @app.get("/api/sessions")
    def list_sessions(ws: Workspace = Depends(current_ws)):
        """This account's sessions, newest first (the History list, on any device)."""
        out = []
        for r in ws.db.query("SELECT id, created_at, updated_at, data FROM sessions ORDER BY updated_at DESC LIMIT 100"):
            d = json.loads(r["data"])
            idea = d["idea_versions"][-1] if d.get("idea_versions") else {}
            out.append({"id": r["id"], "created_at": r["created_at"], "updated_at": r["updated_at"],
                        "title": idea.get("problem") or idea.get("solution") or "(no idea yet)",
                        "versions": len(d.get("idea_versions") or []),
                        "reports": len(ws.store.list_reports(r["id"]))})
        return out

    @app.post("/api/sessions", status_code=201)
    def create_session(ws: Workspace = Depends(current_ws)):
        ses = ws.store.create_session(OPENING)
        return {"session_id": ses["id"], "questions": ses["pending"], "stage": ses["stage"]}

    @app.get("/api/sessions/{sid}")
    def get_session(sid: str, ws: Workspace = Depends(current_ws)):
        return session_view(ws, need(ws.store.get_session(sid), "session"))

    @app.post("/api/sessions/{sid}/messages")
    def message(sid: str, body: MessageIn, ws: Workspace = Depends(current_ws)):
        ses = need(ws.store.get_session(sid), "session")
        check_len(body.text)
        if len(ses["transcript"]) >= 2 * s.max_messages_per_session:
            raise HTTPException(429, "message limit for this session reached")
        about = body.about if body.about != "auto" else ("idea" if ses["stage"] != "profile" else "profile")
        lang = ses["lang"] = detect_lang(body.text) or ses.get("lang", "en")   # questions follow the user
        q = " / ".join(ses["pending"]) or (OPENING if about == "profile" else IDEA_PROMPT[lang])
        if about == "profile":
            ses["transcript"] += [f"Q: {q}", f"A: {body.text}"]
            res = llm_call(pipeline.profile_step, ws.llm, [x for x in ses["transcript"] if not x.startswith("EDIT")],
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
            ext = llm_call(extract_idea, ws.llm, "\n".join(ses["idea_log"]), lang)
            prev = ws.store.current_idea(ses) or {f: None for f in IDEA_FIELDS}
            fields = {f: (ext.get(f) or prev.get(f)) for f in IDEA_FIELDS}
            if not ses["idea_versions"] or any(fields[f] != prev.get(f) for f in IDEA_FIELDS):
                ses["idea_versions"].append({**fields, "version": len(ses["idea_versions"]) + 1,
                                             "missing": [f for f in IDEA_FIELDS if not fields[f]],
                                             "note": body.text[:200]})
            idea = ws.store.current_idea(ses)
            qs = ext.get("follow_up_questions", []) if idea["missing"] else []
            ses["pending"] = qs[:s.max_questions_per_round]
            ses["stage"] = "idea" if idea["missing"] else "ready"
            out = {"updated": "idea", "idea": idea}
        ws.store.save_session(ses)
        return {**out, "questions": ses["pending"], "stage": ses["stage"]}

    @app.post("/api/sessions/{sid}/documents")
    async def upload_document(sid: str, file: UploadFile = File(...), ws: Workspace = Depends(current_ws)):
        """Business plan as input. Every field taken from it has a verified quote; the rest
        is asked in the conversation. Document facts go into the transcripts, so later
        answers in the chat build on them instead of replacing them."""
        ses = need(ws.store.get_session(sid), "session")
        data = await file.read()
        try:
            text = read_document(file.filename or "", data)
        except DocumentError as e:
            code = 415 if "unsupported" in str(e) else 413 if "larger" in str(e) else 422
            raise HTTPException(code, str(e)) from e
        res = llm_call(extract_from_document, ws.llm, file.filename or "document", text)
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
        prev = ws.store.current_idea(ses) or {f: None for f in IDEA_FIELDS}
        fields = {f: res["idea"].get(f) or prev.get(f) for f in IDEA_FIELDS}
        if res["idea"] and (not ses["idea_versions"] or any(fields[f] != prev.get(f) for f in IDEA_FIELDS)):
            ses["idea_versions"].append({**fields, "version": len(ses["idea_versions"]) + 1,
                                         "missing": [f for f in IDEA_FIELDS if not fields[f]],
                                         "note": f"from document {name}"})
        idea = ws.store.current_idea(ses)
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
        ws.store.save_session(ses)
        return {"document": {k: res[k] for k in ("filename", "chars", "truncated")},
                "found": res["found"], "dropped": res["dropped"], "profile": p,
                "profile_missing": ses["profile_missing"], "idea": idea,
                "questions": ses["pending"], "stage": ses["stage"]}

    @app.patch("/api/sessions/{sid}/profile")
    def edit_profile(sid: str, body: ProfileEdit, ws: Workspace = Depends(current_ws)):
        ses = need(ws.store.get_session(sid), "session")
        bad = [k for k in body.changes if k not in PROFILE_FIELDS]
        if bad:
            raise HTTPException(422, f"unknown profile field(s): {bad}; valid: {list(PROFILE_FIELDS)}")
        p = dict(ses.get("profile") or {f: None for f in PROFILE_FIELDS})
        p.update(body.changes)
        ses["profile"], ses["profile_missing"] = p, missing_fields(p)
        ses["transcript"] += [f"EDIT: {k} = {v!r}" for k, v in body.changes.items()]
        ws.store.save_session(ses)
        return {"profile": p, "missing": ses["profile_missing"]}

    # ---------------------------------------------------------------- validation (task)
    def run_validation(ws: Workspace, task: dict, ses: dict, idea: dict, body: ValidateIn):
        task["status"] = "running"
        ws.store.update_task(task)
        try:
            with ws.lock:
                pipeline.save_profile_dict(ws.db, ws.emb, ses["profile"],
                                           [t for t in ses["transcript"] if not t.startswith("EDIT")],
                                           ses.get("profile_rounds", 0))
                pipeline.set_idea(ws.db, None, note=f"{ses['id']} v{idea['version']}",
                                  **{f: idea[f] for f in IDEA_FIELDS if idea.get(f)})
                has_scores = bool(ws.db.query("SELECT 1 FROM scores LIMIT 1"))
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
                    ws.store.update_task(task)

                res = pipeline.validate(ws.llm, ws.emb, ws.db, s, body.domain, body.top, stages,
                                        auto_collect=auto, progress=progress,
                                        report_path=ws.report_path)
                task["current"] = None
                task["stages"] = res["stages"]
                if res["ok"]:
                    rep = pipeline.report_json(ws.db)
                    rep["idea"] = {**{f: idea.get(f) for f in IDEA_FIELDS}, "version": idea["version"]}
                    if idea.get("pivot_from"):
                        rep["idea"]["pivot_from"] = idea["pivot_from"]
                        rep["previous"] = previous_summary(ws, idea["pivot_from"].get("report_id"))
                    md_path = next(x["result"]["path"] for x in res["stages"] if x["stage"] == "report")
                    md = Path(md_path).read_text(encoding="utf-8")
                    md = re.sub(r"for idea version \d+", f"for session {ses['id']}, idea version "
                                f"{idea['version']}", md, count=1)
                    if idea.get("pivot_from"):
                        md = md.replace("\n## Idea (M1)", "\n" + pivot_lines(idea["pivot_from"], rep.get("previous"))
                                        + "\n## Idea (M1)", 1)
                    task["report_id"] = ws.store.save_report(ses["id"], idea["version"], rep, md)
            task["status"] = "done" if task["report_id"] else "failed"
            if not task["report_id"]:
                failed = next((x for x in task["stages"] if not x["ok"]), {})
                task["error"] = f"stage {failed.get('stage')} failed: {failed.get('error')}"
        except Exception as e:  # noqa: BLE001
            log.exception("validation failed")
            task.update(status="failed", error=str(e)[:500])
        ws.store.update_task(task)
        fresh = ws.store.get_session(ses["id"])
        fresh["active_task"] = None
        ws.store.save_session(fresh)

    def start_validation(ws: Workspace, ses: dict, body: ValidateIn) -> dict:
        active = ws.store.get_task(ses["active_task"]) if ses.get("active_task") else None
        if active and active["status"] in ("queued", "running"):
            return {"task": active, "duplicate": True}       # duplicate submission
        idea = ws.store.current_idea(ses)
        if not ses.get("profile"):
            raise HTTPException(409, "no founder profile yet: answer the profile questions first")
        if not idea or not idea.get("problem"):
            raise HTTPException(409, "no idea problem yet: describe the idea first")
        if len(ws.store.list_reports(ses["id"])) >= s.max_validations_per_session:
            raise HTTPException(429, "validation limit for this session reached")
        check_daily(ws)
        task = ws.store.create_task(ses["id"], "validate")
        ses["active_task"] = task["id"]
        ws.store.save_session(ses)
        submit(ws, task, run_validation, task, ses, idea, body)
        return {"task": task, "duplicate": False}

    def check_daily(ws: Workspace) -> None:
        if s.user_daily_validations and accounts.jobs_today(ws.user_id, "validate") >= s.user_daily_validations:
            raise HTTPException(429, f"daily limit of {s.user_daily_validations} validations reached; "
                                     "it resets at 00:00 UTC")
        if s.user_daily_tokens and ws.tokens_today() >= s.user_daily_tokens:
            raise HTTPException(429, f"daily token budget of {s.user_daily_tokens:,} used up; it resets at 00:00 UTC")

    def previous_summary(ws: Workspace, rid: str | None) -> dict | None:
        r = ws.store.get_report(rid) if rid else None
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
    def validate(sid: str, body: ValidateIn, ws: Workspace = Depends(current_ws)):
        return start_validation(ws, need(ws.store.get_session(sid), "session"), body)

    @app.post("/api/sessions/{sid}/pivot", status_code=201)
    def pivot(sid: str, body: PivotIn, ws: Workspace = Depends(current_ws)):
        """One click on M11's pivot: the direction becomes a new idea version (problem = the
        direction; customer kept unless it names another; solution minimally adapted) and the
        new version is validated like any other, so its report can be compared with the old one."""
        ses = need(ws.store.get_session(sid), "session")
        rep = ws.store.get_report(body.report_id)
        if not rep or rep["session_id"] != sid:
            raise HTTPException(404, "report not found in this session")
        active = ws.store.get_task(ses["active_task"]) if ses.get("active_task") else None
        if active and active["status"] in ("queued", "running"):
            raise HTTPException(409, "a validation is still running for this session")
        if body.validate_now and len(ws.store.list_reports(sid)) >= s.max_validations_per_session:
            raise HTTPException(429, "validation limit for this session reached")
        base = next((v for v in ses["idea_versions"] if v["version"] == rep["idea_version"]), None)
        if base is None:
            raise HTTPException(409, "the report's idea version is missing")
        fields = pivot_idea(ws.llm, base, body.direction, [q for q in body.quotes if q.strip()])
        version = len(ses["idea_versions"]) + 1
        new = {**{f: fields[f] for f in IDEA_FIELDS}, "version": version,
               "missing": [f for f in IDEA_FIELDS if not fields[f]],
               "note": f"pivot of v{base['version']} (M11 direction)",
               "pivot_from": {"version": base["version"], "report_id": rep["id"], "advice_id": body.advice_id,
                              "direction": " ".join(body.direction.split()), "changed": fields["changed"]}}
        ses["idea_versions"].append(new)
        ses["transcript"].append(f"PIVOT to v{version}: {new['pivot_from']['direction']}")
        ses["stage"], ses["pending"] = "ready", []
        ws.store.save_session(ses)
        out = {"idea": new, "task": None}
        if body.validate_now:
            out["task"] = start_validation(ws, ses, ValidateIn())["task"]
        return out

    @app.get("/api/tasks/{tid}")
    def get_task(tid: str, ws: Workspace = Depends(current_ws)):
        return need(ws.store.get_task(tid), "task")

    # ---------------------------------------------------------------- layer 2: report and decision
    @app.get("/api/reports/{rid}")
    def get_report(rid: str, ws: Workspace = Depends(current_ws)):
        r = need(ws.store.get_report(rid), "report")
        snapshot = {k: v for k, v in r.items() if k != "markdown"}
        return with_style(snapshot, r["report"], r["report"].get("idea"))

    @app.get("/api/reports/{rid}/export")
    def export_report(rid: str, ws: Workspace = Depends(current_ws)):
        r = need(ws.store.get_report(rid), "report")
        return PlainTextResponse(r["markdown"], media_type="text/markdown; charset=utf-8",
                                 headers={"Content-Disposition": f'attachment; filename="report_{rid}.md"'})

    @app.get("/api/reports/{rid}/print", response_class=HTMLResponse)
    def print_report(rid: str, auto: bool = True, ws: Workspace = Depends(current_ws)):
        """The Markdown report as a clean A4 page; opens the print dialog so it can be saved as PDF.
        Raw HTML in the Markdown is escaped (quotes come from public posts)."""
        import html as _html
        import markdown as md_lib
        r = need(ws.store.get_report(rid), "report")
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

    def business_model_for(ws: Workspace, rid: str, refresh: bool = False) -> dict:
        cached = ws.db.get_json("meta", "key", f"m7:{rid}")
        if cached and not refresh:
            return cached
        r = need(ws.store.get_report(rid), "report")
        out = llm_call(m6_m7.business_model, ws.llm, r["report"])
        out["markdown"] = m6_m7.pricing_markdown(out)
        ws.db.put_json("meta", "key", f"m7:{rid}", out)
        return out

    @app.post("/api/reports/{rid}/business-model")
    def business_model(rid: str, refresh: bool = False, ws: Workspace = Depends(current_ws)):
        """M7: price band from the M5 competitor quotes, the four models compared, a recommendation
        that uses the M3 payment signals, simple unit economics and the benchmark checks."""
        out = business_model_for(ws, rid, refresh)
        return {**out, "html": m67_html(out["markdown"])}

    def run_market(ws: Workspace, task: dict, rid: str) -> None:
        task["status"] = "running"
        ws.store.update_task(task)
        try:
            pricing = business_model_for(ws, rid)
            r = ws.store.get_report(rid)
            out = m6_m7.market_size(ws.llm, r["report"], m67_search, m67_fetch, pricing)
            out["markdown"] = m6_m7.sizing_markdown(out)
            ws.db.put_json("meta", "key", f"m6:{rid}", out)
            task.update(status="done", report_id=rid)
        except Exception as e:  # noqa: BLE001
            log.exception("market sizing failed")
            task.update(status="failed", error=str(e)[:500])
        ws.store.update_task(task)

    @app.post("/api/reports/{rid}/market-size", status_code=202)
    def market_size(rid: str, refresh: bool = False, ws: Workspace = Depends(current_ws)):
        """M6: bottom-up TAM -> SAM -> SOM with a top-down cross-check. Searches and reads pages,
        so it runs on the worker; poll /api/tasks/{id}, then GET this report's market size."""
        r = need(ws.store.get_report(rid), "report")
        if not refresh and ws.db.get_json("meta", "key", f"m6:{rid}"):
            return {"task": None, "cached": True}
        task = ws.store.create_task(r["session_id"], "market_size")
        submit(ws, task, run_market, task, rid)
        return {"task": task, "cached": False}

    @app.get("/api/reports/{rid}/market-size")
    def get_market_size(rid: str, ws: Workspace = Depends(current_ws)):
        need(ws.store.get_report(rid), "report")
        out = need(ws.db.get_json("meta", "key", f"m6:{rid}"), "market size")
        return {**out, "html": m67_html(out["markdown"])}

    @app.post("/api/sessions/{sid}/confirm", status_code=201)
    def confirm(sid: str, body: ConfirmIn, ws: Workspace = Depends(current_ws)):
        ses = need(ws.store.get_session(sid), "session")
        r = need(ws.store.get_report(body.report_id), "report")
        if r["session_id"] != sid:
            raise HTTPException(403, "report belongs to another session")
        idea = ws.store.current_idea(ses)
        if not idea or r["idea_version"] != idea["version"]:
            raise HTTPException(409, f"report is for idea version {r['idea_version']} but the current idea is "
                                     f"version {idea and idea['version']}: validate the current idea first")
        conf = ws.store.confirm(ses, r)
        ses["confirmed_id"] = conf["id"]
        ws.store.save_session(ses)
        return conf

    # ---------------------------------------------------------------- layer 3: M9 / M10
    def public_ws(gid: str) -> Workspace:
        owner = accounts.page_owner(gid) or (None if s.auth else "local")
        if owner is None:
            raise HTTPException(404, "generation not found")
        return spaces.get(owner)

    hero_model = os.getenv("M9_IMAGE_MODEL", "").strip()
    hero_enabled = bool(hero_model and os.getenv("OPENAI_API_KEY", "").strip())

    def with_style(g, report, idea):
        key, direction, signals = m9_m10.choose_style(report, idea)
        typeface, _, _, graphic = LANDING_ART_DIRECTION[key]
        return {**g, "hero_enabled": hero_enabled, "style": {"key": key, "direction": direction, "signals": signals,
                               "typeface": typeface, "graphic": graphic}}

    @app.post("/api/generations", status_code=201)
    def generate(body: GenerateIn, ws: Workspace = Depends(current_ws)):
        conf = need(ws.store.get_confirmation(body.confirmed_id), "confirmation")
        rep = ws.store.get_report(conf["report_id"])["report"]
        existing = ws.store.find_generation(conf["id"], body.kind)
        if existing and not body.regenerate:
            return with_style(existing, rep, conf["idea"])
        if existing and existing["versions"] >= s.max_generations_per_asset:
            raise HTTPException(429, "generation limit for this asset reached; edit the copy instead")
        source = "model"
        try:
            content = llm_call(m9_m10.generate, ws.llm, body.kind, conf, rep)
        except HTTPException as exc:
            if existing or not isinstance(exc.__cause__, StructureError):
                raise
            content = m9_m10.generate_draft(body.kind, conf, rep)
            source = "draft"
        if body.kind == "landing" and existing and "page_options" in existing["content"]:
            content["page_options"] = existing["content"]["page_options"]
        g = ws.store.save_generation(conf["id"], body.kind, content, source,
                                     existing["id"] if existing else None)
        accounts.publish(g["id"], ws.user_id)        # the page itself is public by link
        return with_style(g, rep, conf["idea"])

    @app.get("/api/generations/{gid}")
    def get_generation(gid: str, version: int | None = None, ws: Workspace = Depends(current_ws)):
        return need(ws.store.get_generation(gid, version), "generation")

    @app.put("/api/generations/{gid}")
    def edit_generation(gid: str, body: EditIn, ws: Workspace = Depends(current_ws)):
        g = need(ws.store.get_generation(gid), "generation")
        conf = ws.store.get_confirmation(g["confirmed_id"])
        rep = ws.store.get_report(conf["report_id"])["report"]
        try:
            content = m9_m10.validate_edit(g["kind"], body.content, rep, conf["idea"])
        except Exception as e:  # noqa: BLE001  (pydantic ValidationError and friends)
            raise HTTPException(422, f"edited content does not match the {g['kind']} schema: {e}") from e
        edited = ws.store.save_generation(g["confirmed_id"], g["kind"], content, "edit", gid)
        return with_style(edited, rep, conf["idea"])

    @app.post("/api/generations/{gid}/hero")
    def make_hero(gid: str, ws: Workspace = Depends(current_ws)):
        generation = need(ws.store.get_generation(gid), "generation")
        if generation["kind"] != "landing":
            raise HTTPException(400, "Hero images are for landing pages")
        if not hero_enabled:
            raise HTTPException(503, "Configure M9_IMAGE_MODEL and OPENAI_API_KEY to enable hero images")
        options = generation["content"].get("page_options") or {}
        if options.get("images") or options.get("hero_image"):
            raise HTTPException(409, "This page already has publisher-supplied images")
        key = f"m9-hero:{gid}"
        with ws.lock:
            if not ws.db.get_json("meta", "key", key):
                conf = need(ws.store.get_confirmation(generation["confirmed_id"]), "confirmation")
                rep = need(ws.store.get_report(conf["report_id"]), "report")["report"]
                try:
                    jpeg = generate_hero_image(hero_prompt(conf["idea"], rep), hero_model)
                except Exception as exc:
                    log.exception("M9 hero generation failed")
                    raise HTTPException(502, "Image generation failed. The landing page remains available.") from exc
                ws.db.put_json("meta", "key", key, {"jpeg": jpeg})
        return {"url": f"/api/generations/{gid}/hero"}

    @app.get("/api/generations/{gid}/hero")
    def get_hero(gid: str):
        ws = public_ws(gid)
        need(ws.store.get_generation(gid), "generation")
        image = need(ws.db.get_json("meta", "key", f"m9-hero:{gid}"), "hero image")
        return Response(base64.b64decode(image["jpeg"]), media_type="image/jpeg",
                        headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})

    @app.get("/api/generations/{gid}/html", response_class=HTMLResponse)
    def render(gid: str, version: int | None = None):
        """Public by link: the landing page is shown to potential customers, the deck to an audience."""
        ws = public_ws(gid)
        g = need(ws.store.get_generation(gid, version), "generation")
        conf = ws.store.get_confirmation(g["confirmed_id"])
        rep = ws.store.get_report(conf["report_id"])["report"]
        rep = {**rep, "idea": conf["idea"]}
        if g["kind"] == "landing":
            hero = ws.db.get_json("meta", "key", f"m9-hero:{gid}")
            url = f"/api/generations/{gid}/hero" if hero else ""
            return m9_m10.render_landing(g["content"], rep, gid, generated_hero_url=url)
        return m9_m10.render_pitch(g["content"], rep)

    @app.post("/api/generations/{gid}/signups", status_code=201)
    def signup(gid: str, body: SignupIn):
        """Public: visitors of the landing page sign up here (counts are private to the owner)."""
        ws = public_ws(gid)
        g = need(ws.store.get_generation(gid), "generation")
        if g["kind"] != "landing":
            raise HTTPException(400, "sign-ups are only for landing pages")
        if not _EMAIL.match(body.email) or len(body.reason) > 1000:
            raise HTTPException(422, "invalid email or reason too long")
        return {"id": ws.store.add_signup(gid, body.email, body.would_use, body.reason)}

    @app.get("/api/generations/{gid}/signups")
    def signups(gid: str, ws: Workspace = Depends(current_ws)):
        need(ws.store.get_generation(gid), "generation")
        return ws.store.signup_stats(gid)

    @app.get("/api/usage")
    def usage(ws: Workspace = Depends(current_ws)):
        return ws.db.query("SELECT purpose, COUNT(*) calls, SUM(cache_hit) cache_hits, SUM(1-ok) failed, "
                        "SUM(prompt_tokens) prompt_tokens, SUM(completion_tokens) completion_tokens "
                        "FROM llm_usage GROUP BY purpose ORDER BY purpose")

    return app

