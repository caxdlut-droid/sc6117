"""The M11 HTTP routes as one router, so the same endpoints run in two places:
  - the standalone M11 service (m11/app.py), and
  - the single Startup Validator app (m1_m5/app.py), in the same process as M1-M5 and M9/M10.

  POST /api/m11/advice                 report snapshot -> advice (saved; same report -> same advice)
  GET  /api/m11/advice/{advice_id}     a saved advice
  GET  /api/m11/health                 status, prompt version, model, runs
  GET  /api/m11/usage                  LLM calls and tokens
  GET  /api/m11/static/m11-advice.js   front-end component for the main page"""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from . import advice as adv
from .config import Settings
from .db import Database
from .llm import LLM
from .prompts import PROMPT_VERSION
from .schemas import AdviceIn, AdviceOut

STATIC = Path(__file__).resolve().parent.parent / "static"


def make_router(s: Settings | None = None, llm_client=None) -> APIRouter:
    s = s or Settings.from_env()
    Path(s.db_path).parent.mkdir(parents=True, exist_ok=True)
    db = Database(s.db_path)
    llm = LLM(s, db, llm_client)
    r = APIRouter()

    @r.get("/api/m11/static/m11-advice.js", include_in_schema=False)
    def component():
        return FileResponse(STATIC / "m11-advice.js", media_type="text/javascript")

    @r.get("/api/m11/health")
    def health():
        return {"ok": True, "enabled": s.enabled, "prompt_version": PROMPT_VERSION, "model": s.model,
                "runs": s.runs, "key_set": bool(s.openai_api_key or llm_client)}

    @r.post("/api/m11/advice", response_model=AdviceOut)
    def advice(body: AdviceIn):
        if not s.enabled:
            raise HTTPException(503, "M11 advice is switched off (M11_ENABLED=0); the rest of the app is unaffected")
        # accept the whole GET /api/reports/{id} response as well as its "report" field
        report = body.report["report"] if isinstance(body.report.get("report"), dict) else body.report
        if len(json.dumps(report, ensure_ascii=False)) > s.max_report_chars:
            raise HTTPException(413, f"report longer than {s.max_report_chars} characters")
        aid = adv.advice_id(report, s)
        if not body.refresh and (saved := db.get_advice(aid)):
            return saved
        try:
            out = adv.advise(llm, s, report, body.report_id)
        except adv.AdviceError as e:
            raise HTTPException(422, str(e)) from e
        except RuntimeError as e:
            raise HTTPException(502, str(e)) from e
        return db.save_advice(AdviceOut.model_validate(out).model_dump())

    @r.get("/api/m11/advice/{advice_id}", response_model=AdviceOut)
    def get_advice(advice_id: str):
        saved = db.get_advice(advice_id)
        if saved is None:
            raise HTTPException(404, "advice not found")
        return saved

    @r.get("/api/m11/usage")
    def usage():
        rows = db.query("SELECT purpose, model, COUNT(*) calls, SUM(cache_hit) cache_hits, SUM(1 - ok) failures, "
                        "SUM(prompt_tokens) prompt_tokens, SUM(completion_tokens) completion_tokens "
                        "FROM llm_usage GROUP BY purpose, model ORDER BY purpose")
        return [dict(x) for x in rows]

    return r
