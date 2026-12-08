"""Run the M11 service with a fake model (no key, no cost) to try the page and the API.

  uv run python tools/demo_offline.py        # then open http://localhost:8011

Verdicts and reasons are fake; everything else (conversion, gates, vote, page) is real."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402

from app import create_app  # noqa: E402
from sv11.config import Settings  # noqa: E402
from tests.fakes import FakeOpenAI  # noqa: E402

if __name__ == "__main__":
    app = create_app(Settings(db_path=":memory:"), llm_client=FakeOpenAI(verdicts=("pivot", "drop", "pivot")))
    uvicorn.run(app, host="127.0.0.1", port=8011)
