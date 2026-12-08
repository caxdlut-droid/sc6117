"""M11 Kill / Pivot advice service (FastAPI). One of three parts of Startup Validator:

  M1-M5 (validation, main page)  --report JSON-->  M11 (this service)  --advice-->  M9 / M10

The routes live in sv11/api.py; the main app (m1_m5) mounts the same router in-process,
so the whole agent runs as one server. This standalone service is kept for development.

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

from fastapi import FastAPI
from fastapi.responses import FileResponse

from sv11.api import make_router
from sv11.config import Settings

log = logging.getLogger("sv11.api")
HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples" / "reports"


def create_app(settings: Settings | None = None, llm_client=None) -> FastAPI:
    s = settings or Settings.from_env()
    app = FastAPI(title="Startup Validator M11", version="1.0")

    @app.get("/", include_in_schema=False)
    def demo():
        return FileResponse(HERE / "static" / "demo.html")

    @app.get("/api/m11/examples")
    def examples():
        return [{"name": p.stem, "report": json.loads(p.read_text(encoding="utf-8"))}
                for p in sorted(EXAMPLES.glob("*.json"))]

    app.include_router(make_router(s, llm_client))      # the same routes the main app mounts
    return app
