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
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # m9_m10/
DEMO = HERE.parent / "m1_m5" / "examples" / "web_demo"
sys.path.insert(0, str(HERE))

import m9_m10 as dv  # noqa: E402

_CLUSTER_ROW = re.compile(r"^\| (C\d+) \| (\w+) \| [^|]+\| (\d+) \| [^|]*\| ([^|]+) \|")
_EVIDENCE = re.compile(r'^- \[([^\]]+)\] "(.*)" \(([\w]+), .*\[source\]\((\S+)\)\s*$')
_COMPETITOR = re.compile(r"^\| ([^|]+?) \| (direct|substitute|indirect) \| ([^|]+?) \|")


def report_from_markdown(md: str) -> dict:
    """The parts of a report dict the templates read, rebuilt from report.md."""
    nearest, pains, raw_posts, matched = [], [], 0, 0
    pain = None
    for line in md.splitlines():
        if m := _CLUSTER_ROW.match(line):
            nearest.append({"cluster_id": m[1], "relation": m[2], "n_authors": int(m[3]),
                            "canonical_pain": m[4].strip()})
        elif m := re.search(r"(\d+) independent author\(s\) in total", line):
            matched = int(m[1])
        elif m := re.match(r"- Raw posts: (\d+)", line):
            raw_posts = int(m[1])
        elif line.startswith("## #"):
            pain = {"fit": {"cluster_id": f"P{len(pains) + 1}", "canonical_pain": line[4:].split(" ", 1)[-1]},
                    "score": {"evidence": []}, "competitor_scan": {"matrix": {"rows": []}}}
            pains.append(pain)
        elif pain and (m := _EVIDENCE.match(line)):
            pain["score"]["evidence"].append({"item_id": m[1], "quote": m[2], "platform": m[3],
                                              "source_url": m[4]})
        elif pain and (m := _COMPETITOR.match(line)):
            pain["competitor_scan"]["matrix"]["rows"].append({"name": m[1], "category": m[2], "price": m[3]})
    return {"idea_check": {"nearest": nearest, "matched_authors": matched},
            "traceability": {"raw_posts": raw_posts}, "pains": pains}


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
