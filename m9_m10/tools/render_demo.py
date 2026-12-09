"""Render the M9 landing page and M10 pitch deck from the committed web demo, offline.

No API key, database or server is needed: the evidence index is rebuilt from the demo's
report.md and the copy comes from generated.json (both read from m1_m5/examples/web_demo/,
nothing there is written). Use it while working on the templates in m9_m10/landing.py and
pitch.py (render_landing / render_pitch):

  cd m9_m10
  uv run python tools/render_demo.py                 # writes preview/landing.html, preview/pitch.html

Open the written files in a browser. The landing page's sign-up form only works when served by
the app (it posts to /api/generations/<id>/signups)."""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # m9_m10/
DEMO = HERE.parent / "m1_m5" / "examples" / "web_demo"
sys.path.insert(0, str(HERE))

import m9_m10 as dv

_CLUSTER_ROW = re.compile(r"^\| (C\d+) \| (\w+) \| [^|]+\| (\d+) \| [^|]*\| ([^|]+) \|")
_EVIDENCE = re.compile(r'^- \[([^\]]+)\] "(.*)" \(([\w]+), [^,]*, emotion (\d)/5.*\[source\]\((\S+)\)\s*$')
_FREQ = re.compile(r"^- Frequency: (\d+) of (\d+) authors .*platforms (\d+)")
_RANK = re.compile(r"evidence rank (\d+)")
_PAY = re.compile(r"already paying (\d+), say they would pay (\d+), indirect \(workaround / switching\) (\d+), "
                  r"no payment evidence (\d+)")
_HOURS = re.compile(r"^- Build time: estimated ([\d.]+) h vs available ([\d.]+) h")
_DIM = re.compile(r"^\| (skills|budget|time|channel) \| (\d)/4 \| [^|]*\| ([^|]*) \|")
_GAP = re.compile(r'^- (.+?) \(([^)]+)\): "(.*)" \[source\]\((\S+)\)\s*$')


def report_from_markdown(md: str) -> dict:
    """The parts of a report dict the templates read, rebuilt from report.md."""
    nearest, pains, raw_posts, matched, status = [], [], 0, 0, {}
    pain, cols, in_gaps = None, [], False
    for line in md.splitlines():
        if m := _CLUSTER_ROW.match(line):
            nearest.append({"cluster_id": m[1], "relation": m[2], "n_authors": int(m[3]),
                            "canonical_pain": m[4].strip()})
        elif m := re.search(r"(\d+) independent author\(s\) in total", line):
            matched = int(m[1])
        elif m := re.match(r"- Raw posts: (\d+); status counts: (\{.*\})", line):
            raw_posts, status = int(m[1]), ast.literal_eval(m[2])
        elif line.startswith("## #"):
            name = line[4:].split(" ", 1)[-1]
            pain = {"fit": {"cluster_id": f"P{len(pains) + 1}", "canonical_pain": name.replace(" (matches your idea)", ""),
                            "matches_idea": name.endswith("(matches your idea)"), "dimensions": {}},
                    "score": {"evidence": []}, "competitor_scan": {"matrix": {"rows": [], "feature_columns": []}, "gaps": []}}
            pains.append(pain)
            in_gaps = False
        elif not pain:
            continue
        elif m := _FREQ.match(line):
            pain["score"].update(n_authors=int(m[1]), total_authors=int(m[2]), n_platforms=int(m[3]))
        elif line.startswith("- Combined") and (m := _RANK.search(line)):
            pain["fit"]["evidence_rank"] = int(m[1])
        elif m := _PAY.search(line):
            pain["score"]["payment_breakdown"] = dict(zip(("already_paying", "stated_wtp", "indirect", "none"),
                                                          map(int, m.groups())))
        elif m := _HOURS.match(line):
            pain["fit"].update(estimated_build_hours=float(m[1]), available_hours=float(m[2]))
        elif m := _DIM.match(line):
            pain["fit"]["dimensions"][m[1]] = {"score": int(m[2]), "reasoning": m[3].strip()}
        elif m := _EVIDENCE.match(line):
            pain["score"]["evidence"].append({"item_id": m[1], "quote": m[2], "platform": m[3],
                                              "emotion_intensity": int(m[4]), "source_url": m[5]})
        elif line.startswith("| competitor | type | price |"):
            cols = [c.strip() for c in line.strip("|").split("|")[3:-1]]
            pain["competitor_scan"]["matrix"]["feature_columns"] = cols
        elif cols and (m := re.match(r"^\| ([^|]+?) \| (direct|substitute|indirect) \| ([^|]+?) \|(.*)$", line)):
            cells = [c.strip() for c in m[4].strip("|").split("|")][:len(cols)]
            pain["competitor_scan"]["matrix"]["rows"].append(
                {"name": m[1], "category": m[2], "price": m[3], "features": {c: v == "x" for c, v in zip(cols, cells)}})
        elif line.startswith("Differentiation gaps"):
            in_gaps, cols = True, []
        elif in_gaps and (m := _GAP.match(line)):
            pain["competitor_scan"]["gaps"].append({"gap": m[1], "competitor": m[2], "quote": m[3], "source_url": m[4]})
        elif in_gaps and line.startswith("Searched:"):
            in_gaps = False
    return {"idea_check": {"nearest": nearest, "matched_authors": matched},
            "traceability": {"raw_posts": raw_posts, "status": status}, "pains": pains}

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--demo", default=str(DEMO), help="folder with report.md and generated.json")
    ap.add_argument("--out", default=str(HERE / "preview"), help="where to write landing.html and pitch.html")
    a = ap.parse_args()
    demo, out = Path(a.demo), Path(a.out)
    report = report_from_markdown((demo / "report.md").read_text(encoding="utf-8"))
    gen = json.loads((demo / "generated.json").read_text(encoding="utf-8"))
    idx = dv.evidence_index(report)
    cited = {i for p in gen["landing"]["problem_points"] for i in p["evidence_ids"]}
    cited |= {i for s in gen["pitch"]["slides"] for b in s["bullets"] for i in b["evidence_ids"]}
    if missing := sorted(cited - idx.keys()):
        print(f"warning: {len(missing)} cited id(s) not found in report.md: {', '.join(missing[:5])}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "landing.html").write_text(dv.render_landing(gen["landing"], report, "demo"), encoding="utf-8")
    (out / "pitch.html").write_text(dv.render_pitch(gen["pitch"], report), encoding="utf-8")
    print(f"wrote {out / 'landing.html'} and {out / 'pitch.html'}")


if __name__ == "__main__":
    main()
