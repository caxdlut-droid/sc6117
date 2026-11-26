"""Markdown report: every claim shows its source link and quote."""
from __future__ import annotations

import json
from pathlib import Path

from .db import Database


def build_report(db: Database, path: str = "outputs/report.md") -> str:
    fits = sorted((json.loads(r["data"]) for r in db.query("SELECT data FROM fit_results")),
                  key=lambda r: r["combined"], reverse=True)
    scores = {r["cluster_id"]: json.loads(r["data"]) for r in db.query("SELECT cluster_id, data FROM scores")}
    gaps = {r["cluster_id"]: json.loads(r["data"]) for r in db.query("SELECT cluster_id, data FROM gaps")}
    lines = ["# Startup Validator report", ""]
    pains = db.query("SELECT COUNT(*) n, SUM(accepted) a, SUM(quote_verified) v FROM pain_items")[0]
    lines += [f"Pain items processed: {pains['n']}; accepted: {pains['a'] or 0}; "
              f"quotes verified: {pains['v'] or 0}.", ""]
    for r in fits:
        sc = scores.get(r["cluster_id"], {})
        lines += [f"## #{r['rank']} {r['canonical_pain']}", "",
                  f"- Evidence score **{r['evidence_score']}** | fit **{r['fit_score']}** | "
                  f"combined **{r['combined']}**",
                  f"- Flags: {', '.join(r['flags']) or 'none'} | qualifies: {r['qualifies']} | "
                  f"top-k inclusion under weight perturbation: {sc.get('top_k_inclusion', 0):.0%}",
                  f"- Solution concept (hypothesis, not evidence): {r['solution_concept']}",
                  f"- Cheapest demand test: {r['mvp_test']}",
                  f"- Missing: {', '.join(r['missing']) or 'nothing flagged'}", "",
                  "**Evidence**", ""]
        for e in sc.get("evidence", [])[:6]:
            lines.append(f"- \"{e['quote']}\" ({e['platform']}, signal: {e['payment_signal']}) "
                         f"[source]({e['source_url']})")
        g = gaps.get(r["cluster_id"])
        if g:
            lines += ["", f"**Competitor scan** (coverage: `{g['coverage']}`, direct: {g['n_direct']}, "
                      f"substitutes: {g['n_substitutes']})", ""]
            for comp in db.query("SELECT data FROM competitors WHERE cluster_id=?", (r["cluster_id"],)):
                c = json.loads(comp["data"])
                lines.append(f"- {c['name']} ({c['category']}): {c['pricing_summary']} [source]({c['source_url']})")
            for x in g["gaps"]:
                lines.append(f"- Gap: {x['gap']} -- \"{x['quote']}\" [source]({x['source_url']})")
        lines.append("")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines), encoding="utf-8")
    return path
