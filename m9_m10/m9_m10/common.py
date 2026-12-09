"""Shared by M9 and M10: what the model may cite, the report summary it reads, the
citation check, and the HTML pieces both templates use.

A report is the JSON snapshot the validation (M1-M5) produces: idea, profile,
idea_check and pains (each with fit, score.evidence, competitor_scan and
counter_evidence). Citable ids are evidence item ids (a user quote) and pain cluster
ids (pain-level facts: author counts, scores, fit, hours, competitors, prices)."""
from __future__ import annotations

import html
import json
from urllib.parse import urlsplit

from .style import LANDING_DIRECTIONS, choose_style


def competitor_rows(pain: dict):
    fit = pain.get("fit") or {}
    cluster = fit.get("cluster_id")
    scan = pain.get("competitor_scan") or {}
    if not cluster:
        return
    for number, row in enumerate((scan.get("matrix") or {}).get("rows") or [], 1):
        if row.get("name"):
            category = row.get("category") or "unknown"
            price = row.get("price") if row.get("price_verified") else "unverified"
            yield f"{cluster}-competitor-{number}", row, f"{row['name']} ({category}; price: {price or 'unknown'})"


def evidence_index(report: dict) -> dict[str, dict]:
    """Citable ids in the report: every evidence item (quote + link) and every pain cluster
    (for pain-level facts: author counts, scores, fit, hours, competitors and prices)."""
    idx = {}
    for r in (report.get("idea_check") or {}).get("nearest") or []:
        if not r.get("cluster_id"):
            continue
        idx[r["cluster_id"]] = {"quote": f"{r.get('canonical_pain', '')} ({r.get('n_authors', '?')} authors)",
                                "source_url": "", "platform": "cluster"}
    for p in (report.get("pains") or []):
        f, sc = p.get("fit") or {}, p.get("score") or {}
        if f.get("cluster_id"):
            idx[f["cluster_id"]] = {"quote": f"{f.get('canonical_pain', '')} ({sc.get('n_authors', '?')} authors)",
                                "source_url": "", "platform": "cluster"}
        for ref, row, summary in competitor_rows(p):
            idx[ref] = {
                "quote": summary,
                "source_url": row.get("source_url") or "",
                "platform": "competitor scan",
            }
        for e in (sc.get("evidence") or []):
            if not e.get("item_id"):
                continue
            idx[e["item_id"]] = {"quote": e.get("quote") or "", "source_url": e.get("source_url") or "",
                                 "platform": e.get("platform") or ""}
    return idx


def report_brief(report: dict, quotes_per_pain: int = 5, *, landing: bool = False) -> str:
    """Compact text of the report for the LLM. Evidence quotes carry [item_id] tags; pains
    are named 'cluster C001' (citable for pain-level facts). No other square brackets."""
    idea = report.get("idea") or {}
    prof = report.get("profile") or {}
    ic = report.get("idea_check") or {}
    L = ["IDEA", f"- target customer: {idea.get('target_customer') or 'unknown'}",
         f"- problem: {idea.get('problem') or 'unknown'}", f"- solution: {idea.get('solution') or 'unknown'}",
         "", "FOUNDER PROFILE", prof.get("profile_text") or "unknown", "",
         f"IDEA CHECK: {ic.get('verdict', 'not run')}; matched authors: {ic.get('matched_authors', 0)}"]
    for r in (ic.get("nearest") or [])[:6]:
        if not r.get("cluster_id"):
            continue
        L.append(f"- cluster {r['cluster_id']} ({r.get('relation', 'unknown')}, {r.get('n_authors', 'unknown')} authors, "
                 f"flags: {', '.join((r.get('flags') or [])) or 'none'}): {r.get('canonical_pain', '')}")
    for k, p in enumerate((report.get("pains") or []), 1):
        f, sc, scan = p.get("fit") or {}, p.get("score") or {}, p.get("competitor_scan") or {}
        L += ["", f"PAIN #{k}, cluster {f.get('cluster_id', 'unknown')}: {f.get('canonical_pain', '')}",
              f"- evidence score {f.get('evidence_score')} (rank {f.get('evidence_rank')}), "
              f"{sc.get('n_authors')} authors on {sc.get('n_platforms')} platform(s), "
              f"flags: {', '.join(f.get('flags') or []) or 'none'}",
              f"- payment evidence (authors): {sc.get('payment_breakdown', {})}",
              f"- fit {f.get('fit_score')}; MVP: {(f.get('mvp_proposal') or {}).get('form_factor')} - "
              f"{(f.get('mvp_proposal') or {}).get('description', '')}",
              f"- build hours: estimated {f.get('estimated_build_hours')} vs available {f.get('available_hours')}",
              f"- fit scores: " + ", ".join(f"{d} {v.get('score', 'unknown')}/4" for d, v in (f.get('dimensions') or {}).items()),
              f"- founder is missing: {', '.join((f.get('missing') or [])) or 'nothing flagged'}"]
        for e in (sc.get("evidence") or [])[:quotes_per_pain]:
            if not e.get("item_id"):
                continue
            L.append(f"  [{e['item_id']}] \"{(e.get('quote') or '')[:220]}\" (payment: {e.get('payment_signal', 'none')})")
        if landing:
            rows = (scan.get("matrix") or {}).get("rows") or []
            if rows:
                L.append("- competitors: " + "; ".join(
                    f"{c.get('name')} ({c.get('category')}, price: {c.get('price')})" for c in rows))
        else:
            for ref, _, summary in competitor_rows(p):
                L.append(f"- competitor {ref}: {summary}")
        for g in (scan.get("gaps") or [])[:4]:
            L.append(f"- unmet need in competitor reviews: {g.get('gap') or 'unknown'} (\"{(g.get('quote') or '')[:120]}\")")
        for c in p.get("counter_evidence") or []:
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


def confirmed_brief(confirmed: dict, report: dict, *, landing: bool = False) -> str:
    if landing:
        return (f"CONFIRMED IDEA (version {confirmed['idea_version']}):\n"
                f"{json.dumps(confirmed['idea'], ensure_ascii=False)}\n\n"
                f"VALIDATION REPORT:\n{report_brief(report, landing=True)}")
    theme, direction, signals = choose_style(report, confirmed["idea"])
    return (f"CONFIRMED IDEA (version {confirmed['idea_version']}):\n"
            f"{json.dumps(confirmed['idea'], ensure_ascii=False)}\n\nVALIDATION REPORT:\n{report_brief(report)}\n\n"
            f"EDITORIAL DIRECTION: {direction}. Report-derived style signals: {signals}. "
            f"Landing-page composition, when relevant: {LANDING_DIRECTIONS[theme]} "
            "Use these signals to guide tone and emphasis, not as factual claims.")


E = html.escape

BASE_CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1f;--muted:#5f6368;--accent:#3d5afe;--card:#fff;--line:#e5e3dc;--warn:#b26a00}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--accent)}.tag{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 8px;
color:var(--muted);white-space:nowrap}.assume{color:var(--warn);border-color:var(--warn)}
"""


def safe_source_url(value: str) -> str:
    try:
        parsed = urlsplit(value)
    except ValueError:
        return ""
    return value if parsed.scheme in {"http", "https"} and parsed.hostname else ""


def sources_html(ids: list[str], idx: dict) -> str:
    if not ids:
        return ""
    def item(i):
        e = idx[i]
        url = safe_source_url(e["source_url"])
        if not url:
            return f'<li>{E(e["quote"][:220])} <span class="tag">{E(i)}</span></li>'
        return (f'<li>"{E(e["quote"][:220])}" <a href="{E(url)}" target="_blank" rel="noopener">'
                f'source</a> <span class="tag">{E(e["platform"])}</span></li>')
    ids = list(dict.fromkeys(i for i in ids if i in idx))
    if not ids:
        return ""
    items = "".join(item(i) for i in ids)
    return f'<details class="src"><summary>Sources ({len(ids)})</summary><ul>{items}</ul></details>'
