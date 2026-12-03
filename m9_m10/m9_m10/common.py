"""Shared by M9 and M10: what the model may cite, the report summary it reads, the
citation check, and the HTML pieces both templates use.

A report is the JSON snapshot the validation (M1-M5) produces: idea, profile,
idea_check and pains (each with fit, score.evidence, competitor_scan and
counter_evidence). Citable ids are evidence item ids (a user quote) and pain cluster
ids (pain-level facts: author counts, scores, fit, hours, competitors, prices)."""
from __future__ import annotations

import html
import json


def evidence_index(report: dict) -> dict[str, dict]:
    """Citable ids in the report: every evidence item (quote + link) and every pain cluster
    (for pain-level facts: author counts, scores, fit, hours, competitors and prices)."""
    idx = {}
    for r in (report.get("idea_check") or {}).get("nearest", []):
        idx[r["cluster_id"]] = {"quote": f"{r['canonical_pain']} ({r['n_authors']} authors)",
                                "source_url": "", "platform": "cluster"}
    for p in report.get("pains", []):
        f, sc = p["fit"], p.get("score") or {}
        idx[f["cluster_id"]] = {"quote": f"{f.get('canonical_pain', '')} ({sc.get('n_authors', '?')} authors)",
                                "source_url": "", "platform": "cluster"}
        for e in sc.get("evidence", []):
            idx[e["item_id"]] = {"quote": e["quote"], "source_url": e["source_url"],
                                 "platform": e.get("platform", "")}
    return idx


def report_brief(report: dict, quotes_per_pain: int = 5) -> str:
    """Compact text of the report for the LLM. Evidence quotes carry [item_id] tags; pains
    are named 'cluster C001' (citable for pain-level facts). No other square brackets."""
    idea = report.get("idea") or {}
    prof = report.get("profile") or {}
    ic = report.get("idea_check") or {}
    L = ["IDEA", f"- target customer: {idea.get('target_customer') or 'unknown'}",
         f"- problem: {idea.get('problem') or 'unknown'}", f"- solution: {idea.get('solution') or 'unknown'}",
         "", "FOUNDER PROFILE", prof.get("profile_text", "unknown"), "",
         f"IDEA CHECK: {ic.get('verdict', 'not run')}; matched authors: {ic.get('matched_authors', 0)}"]
    for r in ic.get("nearest", [])[:6]:
        L.append(f"- cluster {r['cluster_id']} ({r['relation']}, {r['n_authors']} authors, "
                 f"flags: {', '.join(r['flags']) or 'none'}): {r['canonical_pain']}")
    for k, p in enumerate(report.get("pains", []), 1):
        f, sc, scan = p["fit"], p.get("score") or {}, p.get("competitor_scan") or {}
        L += ["", f"PAIN #{k}, cluster {f['cluster_id']}: {f.get('canonical_pain', '')}",
              f"- evidence score {f.get('evidence_score')} (rank {f.get('evidence_rank')}), "
              f"{sc.get('n_authors')} authors on {sc.get('n_platforms')} platform(s), "
              f"flags: {', '.join(f.get('flags') or []) or 'none'}",
              f"- payment evidence (authors): {sc.get('payment_breakdown', {})}",
              f"- fit {f.get('fit_score')}; MVP: {(f.get('mvp_proposal') or {}).get('form_factor')} - "
              f"{(f.get('mvp_proposal') or {}).get('description', '')}",
              f"- build hours: estimated {f.get('estimated_build_hours')} vs available {f.get('available_hours')}",
              f"- fit scores: " + ", ".join(f"{d} {v['score']}/4" for d, v in (f.get('dimensions') or {}).items()),
              f"- founder is missing: {', '.join(f.get('missing', [])) or 'nothing flagged'}"]
        for e in sc.get("evidence", [])[:quotes_per_pain]:
            L.append(f"  [{e['item_id']}] \"{e['quote'][:220]}\" (payment: {e.get('payment_signal', 'none')})")
        comps = [r for r in (scan.get("matrix") or {}).get("rows", [])]
        if comps:
            L.append("- competitors: " + "; ".join(f"{c['name']} ({c['category']}, price: {c['price']})" for c in comps))
        for g in scan.get("gaps", [])[:4]:
            L.append(f"- unmet need in competitor reviews: {g['gap']} (\"{g['quote'][:120]}\")")
        for c in p.get("counter_evidence", []):
            L.append(f"- counter-evidence: {c}")
    return "\n".join(L)


def clean_points(points: list[dict], idx: dict) -> tuple[list[dict], int]:
    """Drop evidence ids not in the report; return points and how many ids were dropped."""
    dropped = 0
    for p in points:
        ids = [i for i in dict.fromkeys(p.get("evidence_ids", [])) if i in idx]
        dropped += len(p.get("evidence_ids", [])) - len(ids)
        p["evidence_ids"] = ids
    return points, dropped


def confirmed_brief(confirmed: dict, report: dict) -> str:
    return (f"CONFIRMED IDEA (version {confirmed['idea_version']}):\n"
            f"{json.dumps(confirmed['idea'], ensure_ascii=False)}\n\nVALIDATION REPORT:\n{report_brief(report)}")


E = html.escape

BASE_CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1f;--muted:#5f6368;--accent:#3d5afe;--card:#fff;--line:#e5e3dc;--warn:#b26a00}
@media (prefers-color-scheme:dark){:root{--bg:#15161a;--fg:#ececec;--muted:#a0a4ab;--accent:#8c9eff;
--card:#1e2026;--line:#2e3138;--warn:#ffb74d}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--accent)}.tag{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 8px;
color:var(--muted);white-space:nowrap}.assume{color:var(--warn);border-color:var(--warn)}
"""


def sources_html(ids: list[str], idx: dict) -> str:
    if not ids:
        return ""
    def item(i):
        e = idx[i]
        if not e["source_url"]:          # a pain cluster: name and author count
            return f'<li>{E(e["quote"][:220])} <span class="tag">{E(i)}</span></li>'
        return (f'<li>"{E(e["quote"][:220])}" <a href="{E(e["source_url"])}" target="_blank" rel="noopener">'
                f'source</a> <span class="tag">{E(e["platform"])}</span></li>')
    items = "".join(item(i) for i in ids if i in idx)
    return f'<details class="src"><summary>Sources ({len(ids)})</summary><ul>{items}</ul></details>'


