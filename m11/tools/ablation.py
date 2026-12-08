"""One-factor ablation of the converter on the example reports (needs OPENAI_API_KEY).

  uv run python tools/ablation.py --runs 5

Four converter settings x each example report x N independent calls of the frozen v3 prompt
(gpt-4.1-mini, temperature 0.2), using the same per-run code as the service (validation,
one retry, gates). Settings:
  A  dedupe off, all caveats      = converter 1.0 (the first trial)
  B  dedupe on,  all caveats      = converter 1.2 (current default)
  C  dedupe off, repeated caveats skipped
  D  dedupe on,  repeated caveats skipped = converter 1.1 (first real_check)
A and D reproduce the earlier inputs exactly (tests/test_convert.py). Answers are cached in
data/m11.db, so runs already made with the same input are reused and marked as cached.
Writes results/ablation/runs.jsonl and results/ablation/summary.md. No blind labels exist for
these reports: the ablation measures sensitivity, not accuracy."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sv11 import advice as adv  # noqa: E402
from sv11 import convert  # noqa: E402
from sv11.config import Settings  # noqa: E402
from sv11.db import Database  # noqa: E402
from sv11.llm import LLM  # noqa: E402

SETTINGS = {"A": (False, False, "1.0: dedupe off, all caveats"),
            "B": (True, False, "1.2: dedupe on, all caveats"),
            "C": (False, True, "dedupe off, repeated caveats skipped"),
            "D": (True, True, "1.1: dedupe on, repeated caveats skipped")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=5)
    a = ap.parse_args(argv)
    s = Settings.from_env()
    if not s.openai_api_key:
        sys.exit("OPENAI_API_KEY is not set: copy .env.example to .env and add it")
    llm = LLM(s, Database(s.db_path))
    out = ROOT / "results" / "ablation"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with (out / "runs.jsonl").open("w", encoding="utf-8") as fh:
        for p in sorted((ROOT / "examples" / "reports").glob("*.json")):
            report = json.loads(p.read_text(encoding="utf-8"))
            for key, (dedupe, skip, label) in SETTINGS.items():
                case = convert.report_to_case(report, p.stem, max_pains=s.max_pains, quotes_per_pain=s.quotes_per_pain,
                                              gaps_per_pain=s.gaps_per_pain, dedupe_competitors=dedupe,
                                              skip_repeated_caveats=skip)
                for r in range(a.runs):
                    res = adv.run_once(llm, case, r)
                    row = {"report": p.stem, "setting": key, "label": label, "n_evidence": len(case["evidence"]),
                           **{k: v for k, v in res.items() if k != "output"},
                           "cited": sorted({i for part in ("reasons", "counter_evidence")
                                            for x in res["output"].get(part) or [] for i in x.get("evidence_ids") or []}),
                           "pivot_target": res["output"].get("pivot_target")}
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                    rows.append(row)
                got = Counter(x["verdict"] for x in rows if x["report"] == p.stem and x["setting"] == key)
                print(f"{p.stem} {key} ({len(case['evidence'])} items): {dict(got)}", flush=True)
    L = ["# Converter ablation on the M1-M5 example reports", "",
         f"Frozen prompt v3, {s.model}, temperature {s.temperature}, {a.runs} independent runs per cell. "
         "No blind labels: this measures sensitivity to the input, not accuracy.", "",
         "| Report | Setting | Items | proceed | pivot | drop | invalid | cached runs |", "|---|---|---|---|---|---|---|---|"]
    for rep in sorted({x["report"] for x in rows}):
        for key, (_, _, label) in SETTINGS.items():
            cell = [x for x in rows if x["report"] == rep and x["setting"] == key]
            v = Counter(x["verdict"] for x in cell if x["valid"])
            L.append(f"| {rep} | {key} ({label}) | {cell[0]['n_evidence']} | {v['proceed']} | {v['pivot']} | {v['drop']} | "
                     f"{sum(not x['valid'] for x in cell)} | {sum(x['cache_hit'] for x in cell)} |")
    tok = sum(x["prompt_tokens"] + x["completion_tokens"] for x in rows)
    L += ["", f"New tokens: {tok:,}."]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
