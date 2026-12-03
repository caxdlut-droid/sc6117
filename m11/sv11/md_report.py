"""Rebuild the parts of an M1-M5 report snapshot that M11 reads, from the report's Markdown.

Only for this trial: the repository's example reports exist as Markdown, while the web app
returns the same report as JSON (GET /api/reports/{id}). The structure produced here follows
the JSON keys of the M1-M5 code (sv/pipeline.py report_json, sv/m1_idea.py, sv/scoring.py,
sv/m5_competitors.py), so the converter in convert.py works on both. Fields M11 does not
use (fit dimensions, funnel, sensitivity) are not rebuilt."""
from __future__ import annotations

import re
from pathlib import Path

_EVIDENCE = re.compile(r'^- \[(?P<id>[^\]]+)\] "(?P<quote>.*)" \((?P<meta>[^()]*)\) \[source\]\((?P<url>[^)]*)\)\s*$')
_GAP = re.compile(r'^- (?P<gap>.+?) \((?P<comp>[^()]+)\): "(?P<quote>.*)" \[source\]\((?P<url>[^)]*)\)\s*$')
_FREQ = re.compile(r"Frequency: (\d+) of (\d+) authors.*?platforms (\d+); flags: (.*)$")
_PAY = re.compile(r"already paying (\d+), say they would pay (\d+), indirect \(workaround / switching\) (\d+), "
                  r"no payment evidence (\d+)")
_SCORE = re.compile(r"evidence \*\*([\d.]+)\*\* x fit \*\*([\d.]+)\*\* \(evidence rank (\d+)")
_SCAN = re.compile(r"\*\*Competitor scan \(M5\)\*\*: coverage `([^`]+)`.*?sources (.*)$")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _flags(text: str) -> list[str]:
    t = text.strip()
    return [] if t in {"", "-", "none"} else [f.strip() for f in t.split(",")]


def parse(text: str) -> dict:
    lines = text.splitlines()
    idea: dict = {}
    for ln in lines:
        for key, label in (("target_customer", "Target customer"), ("problem", "Problem"), ("solution", "Solution")):
            if ln.startswith(f"- {label}: ") and key not in idea:
                idea[key] = ln.split(": ", 1)[1].strip()
    m = re.search(r"idea version (\d+)", text)
    if m:
        idea["version"] = int(m.group(1))

    verdict = re.search(r"\*\*Evidence check: `([^`]+)`", text)
    nearest = []
    in_table = False
    for ln in lines:
        if ln.startswith("| cluster | relation |"):
            in_table = True
            continue
        if in_table:
            if not ln.startswith("|"):
                break
            c = _cells(ln)
            if c[0].startswith("---") or len(c) < 6:
                continue
            rank = re.search(r"\(#(\d+)\)", c[2])
            nearest.append({"cluster_id": c[0], "relation": c[1], "evidence_score": float(c[2].split()[0]),
                            "evidence_rank": int(rank.group(1)) if rank else None, "n_authors": int(c[3]),
                            "flags": _flags(c[4]), "canonical_pain": c[5]})
    by_text = {r["canonical_pain"]: r["cluster_id"] for r in nearest}
    idea_check = {"verdict": verdict.group(1) if verdict else None,
                  "matched_cluster_ids": [r["cluster_id"] for r in nearest if r["relation"] == "same_problem"],
                  "nearest": nearest}

    pains = []
    starts = [i for i, ln in enumerate(lines) if re.match(r"^## #\d+ ", ln)]
    for n, i in enumerate(starts):
        block = lines[i:starts[n + 1] if n + 1 < len(starts) else len(lines)]
        head = re.sub(r"^## #\d+ ", "", block[0]).replace(" (matches your idea)", "").strip()
        cid = by_text.get(head) or f"P{n + 1:02d}"
        fit = {"cluster_id": cid, "canonical_pain": head, "flags": []}
        score: dict = {"evidence": []}
        scan: dict = {"matrix": {"rows": []}, "gaps": []}
        counter: list[str] = []
        section = None
        header: list[str] = []
        for ln in block[1:]:
            if ln.startswith("**Evidence (M2/M3)**"):
                section = "evidence"; continue
            if ln.startswith("**Competitor scan (M5)**"):
                section = "scan"
                if (s := _SCAN.search(ln)):
                    scan["coverage"] = s.group(1)
                    scan["sources"] = [x.strip() for x in s.group(2).split(",")]
                continue
            if ln.startswith("**Counter-evidence and gaps**"):
                section = "counter"; continue
            if ln.startswith("**Founder fit (M4)**"):
                section = "fit"; continue
            if (f := _FREQ.search(ln)):
                score.update(n_authors=int(f.group(1)), n_sample=int(f.group(2)), n_platforms=int(f.group(3)))
                fit["flags"] = _flags(f.group(4))
            if (p := _PAY.search(ln)):
                score["payment_breakdown"] = dict(zip(("already_paying", "stated_wtp", "indirect", "none"),
                                                      map(int, p.groups())))
            if (sc := _SCORE.search(ln)):
                fit.update(evidence_score=float(sc.group(1)), fit_score=float(sc.group(2)),
                           evidence_rank=int(sc.group(3)))
            if section == "evidence" and (e := _EVIDENCE.match(ln)):
                meta = [x.strip() for x in e.group("meta").split(",")]
                pay = next((x.split(":", 1)[1].strip() for x in meta if x.startswith("payment:")), "none")
                score["evidence"].append({"item_id": e.group("id"), "quote": e.group("quote"),
                                          "source_url": e.group("url"), "platform": meta[0],
                                          "post_date": meta[1] if len(meta) > 1 and meta[1] != "date unknown" else None,
                                          "payment_signal": pay})
            elif section == "scan":
                if ln.startswith("| competitor |"):
                    header = _cells(ln)
                elif ln.startswith("|") and header and not ln.startswith("|---"):
                    c = _cells(ln)
                    url = re.search(r"\((http[^)]+)\)", c[-1])
                    scan["matrix"]["rows"].append({"name": c[0], "category": c[1], "price": c[2],
                                                   "source_url": url.group(1) if url else ""})
                elif (g := _GAP.match(ln)):
                    scan["gaps"].append({"gap": g.group("gap"), "competitor": g.group("comp"),
                                         "quote": g.group("quote"), "source_url": g.group("url")})
            elif section == "counter" and ln.startswith("- "):
                counter.append(ln[2:].strip())
        if not scan["matrix"]["rows"] and not scan.get("coverage"):
            scan = {}
        pains.append({"fit": fit, "score": score, "competitor_scan": scan, "counter_evidence": counter})
    return {"idea": idea, "idea_check": idea_check, "pains": pains,
            "_note": "Rebuilt from the Markdown report for the M11 trial; not the original JSON snapshot."}


def load(path: str | Path) -> dict:
    return parse(Path(path).read_text(encoding="utf-8"))
