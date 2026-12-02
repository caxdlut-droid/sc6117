"""One real run of the service on the example reports (needs OPENAI_API_KEY in .env).

  uv run python tools/real_check.py

Calls the same code path as POST /api/m11/advice, in process, and saves each advice to
results/real_check/<report>.json plus a short summary.md. Cost: about 6 calls of 4-5k tokens."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app import create_app  # noqa: E402
from sv11.config import Settings  # noqa: E402

if __name__ == "__main__":
    s = Settings.from_env()
    if not s.openai_api_key:
        sys.exit("OPENAI_API_KEY is not set: copy .env.example to .env and add it")
    out = ROOT / "results" / "real_check"
    out.mkdir(parents=True, exist_ok=True)
    c = TestClient(create_app(s))
    lines = ["# M11 service: real run on the example reports", "",
             f"Model {s.model}, temperature {s.temperature}, {s.runs} runs per report.", "",
             "| Report | Verdict | Confidence | Votes | Invalid runs | Tokens |", "|---|---|---|---|---|---|"]
    for p in sorted((ROOT / "examples" / "reports").glob("*.json")):
        r = c.post("/api/m11/advice", json={"report": json.loads(p.read_text(encoding="utf-8")), "report_id": p.stem})
        if r.status_code != 200:
            sys.exit(f"{p.stem}: HTTP {r.status_code} {r.text[:300]}")
        a = r.json()
        (out / f"{p.stem}.json").write_text(json.dumps(a, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        m = a["meta"]
        lines.append(f"| {p.stem} | {a['verdict']} | {a['confidence']} | {a['agreement']['votes']} | "
                     f"{sum(not x['valid'] for x in a['runs'])} | {m['prompt_tokens'] + m['completion_tokens']} |")
        print(lines[-1], flush=True)
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved to {out}")
