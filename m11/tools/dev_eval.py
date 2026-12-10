"""M11 prompt versions on the blind-labelled development cases (needs OPENAI_API_KEY).

    uv run python tools/dev_eval.py                      # v3, v4 and v5, 3 runs each
    uv run python tools/dev_eval.py --prompts m11_v5     # one version

eval_dev/cases.json holds 39 founder cases from the M11 blind-label sheet, rebuilt in English by
eval_dev/build_cases.py, with the verdicts of annotators A-E (blind) and F (not blind). None of
these cases was used to write v4 or v5, so this is the out-of-sample check of those prompts.

Each case runs exactly as in the service: N calls of the prompt, validation with one retry, the
majority vote. Answers are cached in data/m11.db, so a re-run costs nothing.
Writes results/dev_eval/runs.jsonl and results/dev_eval/summary.md.

The reference is the majority of A-E; a tie keeps every tied verdict, and a judge matches when its
verdict is one of them. The cases are a reconstruction (English translation, untyped evidence),
not the exact inputs of the original v3 development run, so v3's numbers here can differ from the
17/20 reported for that run."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sv11 import advice as adv  # noqa: E402
from sv11.config import Settings  # noqa: E402
from sv11.db import Database  # noqa: E402
from sv11.llm import LLM  # noqa: E402

HUMANS = ("A", "B", "C", "D", "E")
WATCH = {"B13": "free Splitwise alternative", "B25": "flatmate splitting subscription",
         "B19": "QuickBooks alternative (price rises)", "B24": "Teachable alternative (no search demand)",
         "B20": "yet another Pomodoro timer", "B07": "budgeting app for ex-Mint users"}


def majority(labels: dict, who=HUMANS) -> set[str]:
    c = Counter(labels[a] for a in who if a in labels)
    if not c:
        return set()
    top = max(c.values())
    return {v for v, n in c.items() if n == top}


def score(cases: list[dict], pred: dict[str, str | None]) -> dict:
    ok = [c for c in cases if pred.get(c["case_id"])]
    m = {c["case_id"]: majority(c["labels"]) for c in cases}
    drop_cases = [c for c in ok if m[c["case_id"]] == {"drop"}]
    keep_cases = [c for c in ok if "drop" not in m[c["case_id"]]]
    loo = sum(sum(pred[c["case_id"]] in majority(c["labels"], [b for b in HUMANS if b != a]) for c in ok)
              for a in HUMANS) / len(HUMANS)
    return {
        "n": len(ok),
        "match": sum(pred[c["case_id"]] in m[c["case_id"]] for c in ok),
        "loo_vs_four": round(loo, 1),
        "drop_recall": (sum(pred[c["case_id"]] == "drop" for c in drop_cases), len(drop_cases)),
        "false_drop": (sum(pred[c["case_id"]] == "drop" for c in keep_cases), len(keep_cases)),
        "false_proceed": (sum(pred[c["case_id"]] == "proceed" for c in drop_cases), len(drop_cases)),
        "dist": dict(Counter(pred[c["case_id"]] for c in ok)),
    }


def fmt(x) -> str:
    return f"{x[0]}/{x[1]}" if isinstance(x, tuple) else str(x)


def main(argv=None, llm=None, out=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prompts", nargs="+", default=list(adv.SYSTEMS))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--cases", default=str(ROOT / "eval_dev" / "cases.json"))
    a = ap.parse_args(argv)
    s = llm.s if llm else Settings.from_env()
    if llm is None:
        if not s.openai_api_key:
            sys.exit("OPENAI_API_KEY is not set: copy .env.example to .env and add it")
        llm = LLM(s, Database(s.db_path))
    cases = json.loads(Path(a.cases).read_text("utf-8"))
    out = Path(out) if out else ROOT / "results" / "dev_eval"
    out.mkdir(parents=True, exist_ok=True)
    preds: dict[str, dict[str, str | None]] = {}
    with (out / "runs.jsonl").open("w", encoding="utf-8") as fh:
        for version in a.prompts:
            instruction = adv.system_prompt(version)
            preds[version] = {}
            for c in cases:
                case = {"case_id": c["case_id"], "idea": c["idea"], "evidence": c["evidence"]}
                runs = [adv.run_once(llm, case, r, instruction) for r in range(a.runs)]
                try:
                    chosen, agreement, _ = adv.aggregate(runs)
                    verdict = chosen["verdict"]
                except adv.AdviceError:
                    verdict, agreement = None, {}
                preds[version][c["case_id"]] = verdict
                fh.write(json.dumps({"prompt": version, "case_id": c["case_id"], "verdict": verdict,
                                     "votes": agreement.get("votes"), "team": sorted(majority(c["labels"])),
                                     "reasons": [r["claim"] for r in (chosen["output"].get("reasons") or [])][:3]
                                     if verdict else []}, ensure_ascii=False) + "\n")
                print(f"{version} {c['case_id']}: {verdict} {agreement.get('votes')} (team {'/'.join(sorted(majority(c['labels'])))})",
                      flush=True)
    ids = [c["case_id"] for c in cases]
    judges = {**{v: preds[v] for v in a.prompts},
              "always drop": {i: "drop" for i in ids}, "always proceed": {i: "proceed" for i in ids},
              "annotator F (not blind)": {c["case_id"]: c["labels"].get("F") for c in cases}}
    team = Counter(v for c in cases for v in majority(c["labels"]))
    L = ["# M11 prompt versions on the blind-labelled development cases", "",
         f"{len(cases)} founder cases, reference = majority of five blind annotators (A-E; ties keep both). "
         f"Team majority verdicts: {dict(team)}. {s.model}, temperature {s.temperature}, {a.runs} runs per case.", "",
         "drop recall = drop where the team majority is drop; false drop = drop where the team majority has no drop; "
         "false proceed = proceed where the team majority is drop.", "",
         "| judge | match team majority | vs other four (mean) | drop recall | false drop | false proceed | verdicts |",
         "|---|---|---|---|---|---|---|"]
    for name, pred in judges.items():
        sc = score(cases, pred)
        L.append(f"| {name} | {sc['match']}/{sc['n']} | {sc['loo_vs_four']} | {fmt(sc['drop_recall'])} | "
                 f"{fmt(sc['false_drop'])} | {fmt(sc['false_proceed'])} | "
                 + ", ".join(f"{k} {v}" for k, v in sorted(sc["dist"].items())) + " |")
    humans = [sum(c["labels"][h] in majority(c["labels"], [b for b in HUMANS if b != h]) for c in cases if h in c["labels"])
              for h in HUMANS]
    L += ["", f"A single annotator matches the majority of the other four on {sum(humans) / len(humans):.1f} of {len(cases)} on average.",
          "", "## Cases to watch (similar to errors seen in the end-to-end evaluation)", "",
          "| case | what | team votes | " + " | ".join(a.prompts) + " |", "|---|---|---|" + "---|" * len(a.prompts)]
    by_id = {c["case_id"]: c for c in cases}
    for cid, what in WATCH.items():
        votes = Counter(by_id[cid]["labels"][h] for h in HUMANS if h in by_id[cid]["labels"])
        L.append(f"| {cid} | {what} | " + ", ".join(f"{k} {v}" for k, v in sorted(votes.items())) + " | "
                 + " | ".join(str(preds[v].get(cid)) for v in a.prompts) + " |")
    L += ["", "## All cases", "", "| case | team majority | " + " | ".join(a.prompts) + " |",
          "|---|---|" + "---|" * len(a.prompts)]
    for c in cases:
        L.append(f"| {c['case_id']} | {'/'.join(sorted(majority(c['labels'])))} | "
                 + " | ".join(str(preds[v].get(c["case_id"])) for v in a.prompts) + " |")
    md = "\n".join(L) + "\n"
    (out / "summary.md").write_text(md, encoding="utf-8")
    print("\n" + md)
    return md


if __name__ == "__main__":
    main()
