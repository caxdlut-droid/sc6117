"""M11 Kill / Pivot advice service (FastAPI). One of three parts of Startup Validator:

  M1-M5 (validation, main page)  --report JSON-->  M11 (this service)  --advice-->  M9 / M10

The main app forwards /api/m11/* here, so the browser talks to one address.

  POST /api/m11/advice                 report snapshot -> advice (saved; same report -> same advice)
  GET  /api/m11/advice/{advice_id}     a saved advice
  GET  /api/m11/health                 status, prompt version, model, runs
  GET  /api/m11/usage                  LLM calls and tokens
  GET  /api/m11/examples               example reports for the demo page
  GET  /api/m11/static/m11-advice.js   front-end component for the main page
  GET  /                               standalone demo page

Run: uv run uvicorn app:create_app --factory --port 8011"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from sv11 import advice as adv
from sv11.config import Settings
from sv11.db import Database
from sv11.llm import LLM
from sv11.prompts import PROMPT_VERSION
from sv11.schemas import AdviceIn, AdviceOut

log = logging.getLogger("sv11.api")
HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples" / "reports"


def create_app(settings: Settings | None = None, llm_client=None) -> FastAPI:
    s = settings or Settings.from_env()
    db = Database(s.db_path)
    llm = LLM(s, db, llm_client)
    app = FastAPI(title="Startup Validator M11", version="1.0")

    def need(obj, what: str):
        if obj is None:
            raise HTTPException(404, f"{what} not found")
        return obj

    # ---------------------------------------------------------------- pages
    @app.get("/", include_in_schema=False)
    def demo():
        return FileResponse(HERE / "static" / "demo.html")

    @app.get("/api/m11/static/m11-advice.js", include_in_schema=False)
    def component():
        return FileResponse(HERE / "static" / "m11-advice.js", media_type="text/javascript")

    # ---------------------------------------------------------------- API
    @app.get("/api/m11/health")
    def health():
        return {"ok": True, "enabled": s.enabled, "prompt_version": PROMPT_VERSION, "model": s.model,
                "runs": s.runs, "key_set": bool(s.openai_api_key or llm_client)}

    @app.post("/api/m11/advice", response_model=AdviceOut)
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

    @app.get("/api/m11/advice/{advice_id}", response_model=AdviceOut)
    def get_advice(advice_id: str):
        return need(db.get_advice(advice_id), "advice")

    @app.get("/api/m11/usage")
    def usage():
        rows = db.query("SELECT purpose, model, COUNT(*) calls, SUM(cache_hit) cache_hits, SUM(1 - ok) failures, "
                        "SUM(prompt_tokens) prompt_tokens, SUM(completion_tokens) completion_tokens "
                        "FROM llm_usage GROUP BY purpose, model ORDER BY purpose")
        return [dict(r) for r in rows]

    @app.get("/api/m11/examples")
    def examples():
        return [{"name": p.stem, "report": json.loads(p.read_text(encoding="utf-8"))}
                for p in sorted(EXAMPLES.glob("*.json"))]

    return app
