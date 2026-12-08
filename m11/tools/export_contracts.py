"""Write the M11 contracts: JSON Schemas from sv11/schemas.py and example request/response files.

  uv run python tools/export_contracts.py

The example response is produced offline with a fake model (tests/fakes.py): it shows the
format only, not a real M11 judgement. tests/test_contracts.py fails if the committed files
differ from what this script writes, so a format change cannot go unnoticed."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sv11 import advice as adv  # noqa: E402
from sv11.config import Settings  # noqa: E402
from sv11.db import Database  # noqa: E402
from sv11.llm import LLM  # noqa: E402
from sv11.schemas import AdviceIn, AdviceOut  # noqa: E402
from tests.fakes import FakeOpenAI  # noqa: E402

C = ROOT / "contracts"
FIXED_TIME = "2026-12-02T00:00:00+00:00"


def dump(path: Path, obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def contract_files() -> dict[Path, str]:
    report = json.loads((ROOT / "examples" / "reports" / "ntu_shared_bills_2026-12-01.json").read_text(encoding="utf-8"))
    s = Settings(db_path=":memory:")
    out = adv.advise(LLM(s, Database(":memory:"), FakeOpenAI(verdicts=("drop", "drop", "pivot"))), s, report,
                     "rep_example")
    out["meta"]["created_at"] = FIXED_TIME
    AdviceOut.model_validate(out)
    return {
        C / "m11_advice_request.schema.json": dump(C, AdviceIn.model_json_schema()),
        C / "m11_advice_response.schema.json": dump(C, AdviceOut.model_json_schema()),
        C / "examples" / "m11_advice_request.json": dump(C, {"report": report, "report_id": "rep_example"}),
        C / "examples" / "m11_advice_response.json": dump(C, out),
    }


if __name__ == "__main__":
    for path, text in contract_files().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print("wrote", path.relative_to(ROOT))
