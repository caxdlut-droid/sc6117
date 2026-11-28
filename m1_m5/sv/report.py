"""Markdown validation report. Every factual line carries its source link and quote;
anything without verifiable support is counted as unsupported, not hidden."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from .db import Database
from .m1_profile import load_profile
from .m4_fit import load_fits
from .m5_competitors import load_scan


def _cell(x) -> str:
    return str(x).replace("|", "\\|").replace("\n", " ")


def traceability(db: Database) -> dict:
    """Counts for the 'evidence traceability' metric of the evaluation plan."""
    status = Counter(r["status"] for r in db.query("SELECT status FROM pain_items"))
    ann = [a for a in db.all_json("annotations")]
    fits = db.all_json("fit_results")
    comps = [json.loads(r["data"]) for r in db.query("SELECT data FROM competitors")]
    claimed = status.get("accepted", 0) + status.get("quote_not_in_source", 0)
    return {
        "raw_posts": db.query("SELECT COUNT(*) n FROM raw_posts")[0]["n"],
        "status": dict(status),
        "pain_claims": claimed,
        "unsupported_quotes": status.get("quote_not_in_source", 0),
        "unsupported_rate": round(status.get("quote_not_in_source", 0) / claimed, 4) if claimed else None,
        "m3_downgraded_annotations": sum(bool(a.get("downgraded")) for a in ann),
        "m4_citation_resets": sum(len(f.get("citation_resets", [])) for f in fits),
        "m5_prices_unverified": sum(c.get("pricing_quote") == "" and c.get("price", "").startswith("unknown (")
                                    for c in comps),
        "m5_prices_not_published": sum(c.get("price") == "not published" for c in comps),
        "structure_errors": status.get("structure_error", 0)
                            + sum(a.get("status") == "structure_error" for a in ann)
                            + sum(f.get("status") == "structure_error" for f in fits),
    }


def build_report(db: Database, path: str = "outputs/report.md") -> str:
    t = traceability(db)
    L = ["# Startup Validator report (M1-M5)", ""]
    try:
        prof, _ = load_profile(db)
        L += ["## Founder profile (M1)", "", "```", prof["profile_text"], "```",
              f"Missing or vague: {', '.join(prof['missing']) or 'nothing'}", ""]
    except SystemExit:
        L += ["## Founder profile (M1)", "", "_No profile yet._", ""]

    L += ["## Evidence funnel and traceability", "",
          f"- Raw posts: {t['raw_posts']}; status counts: {t['status']}",
          f"- Pain claims with a quote: {t['pain_claims']}; unsupported (quote not in source, dropped): "
          f"{t['unsupported_quotes']}" + (f" ({t['unsupported_rate']:.1%})" if t["unsupported_rate"] is not None else ""),
          f"- M3 annotations downgraded (evidence phrase not in quote): {t['m3_downgraded_annotations']}",
          f"- M4 fit scores reset (no citation in profile): {t['m4_citation_resets']}",
          f"- M5 prices not verifiable: {t['m5_prices_unverified']}; not published: {t['m5_prices_not_published']}",
          f"- Outputs that failed the schema twice (manual review): {t['structure_errors']}", ""]

    sens = db.get_json("meta", "key", "m3_sensitivity")
    if sens and sens.get("mean_jaccard") is not None:
        same = sum(v["same_set"] for v in sens["variants"])
        L += [f"Weight sensitivity (each weight +/-0.1): top-5 unchanged in {same}/{len(sens['variants'])} "
              f"variants, mean Jaccard {sens['mean_jaccard']}.", ""]

    for f in load_fits(db, selected_only=True):
        sc = db.get_json("scores", "cluster_id", f["cluster_id"]) or {}
        L += [f"## #{f['rank']} {f['canonical_pain']}", "",
              f"- Combined **{f['combined']}** = evidence **{f['evidence_score']}** x fit **{f['fit_score']}** "
              f"(evidence rank {f['evidence_rank']}, top-5 stability {sc.get('top_k_stability', 0):.0%})",
              f"- Authors {sc.get('n_authors')} / items {sc.get('n_items')} / platforms {sc.get('n_platforms')}; "
              f"flags: {', '.join(f['flags']) or 'none'}",
              "- Scores: " + ", ".join(f"{k} {v:.2f}" for k, v in sc.get("scores", {}).items()),
              "", "**Founder fit (M4)**", ""]
        mvp = f.get("mvp_proposal") or {}
        if mvp:
            L.append(f"- Leanest MVP (hypothesis, not evidence): `{mvp['form_factor']}` - {mvp['description']}"
                     + (f" (native needed: {mvp['native_required_reason']})" if mvp.get("native_required_reason") else ""))
        if f.get("estimated_build_hours") is not None:
            avail = f.get("available_hours")
            L.append(f"- Build time: estimated {f['estimated_build_hours']} h vs available "
                     f"{'unknown' if avail is None else f'{avail:g} h'} (hours/week x 8)")
        L += ["", "| dimension | score | cited from profile | reasoning |", "|---|---|---|---|"]
        for d, v in f.get("dimensions", {}).items():
            L.append(f"| {d} | {v['score']}/4 | {_cell(v['cited_from_profile'] or '-')} | {_cell(v['reasoning'])} |")
        L += ["", f"Missing: {', '.join(f.get('missing', [])) or 'nothing flagged'}"]
        for r in f.get("adjustments", f.get("citation_resets", [])):
            L.append(f"- adjusted: {r}")
        L += ["", "**Evidence (M2/M3)**", ""]
        for e in sc.get("evidence", [])[:8]:
            L.append(f"- [{e['item_id']}] \"{_cell(e['quote'])}\" ({e['platform']}, emotion {e['emotion_intensity']}/5, "
                     f"payment: {e['payment_signal']}) [source]({e['source_url']})")
        scan, comps = load_scan(db, f["cluster_id"])
        if scan:
            L += ["", f"**Competitor scan (M5)**: coverage `{scan['coverage']}`, direct {scan['n_direct']}, "
                      f"substitutes {scan['n_substitutes']}, sources {', '.join(scan['sources']) or '-'}", ""]
            m = scan["matrix"]
            if m["rows"]:
                cols = m["feature_columns"]
                L += ["| competitor | type | price | " + " | ".join(_cell(c) for c in cols) + " | source |",
                      "|---|---|---|" + "---|" * len(cols) + "---|"]
                for r in m["rows"]:
                    price = r["price"] + ("" if r["price_verified"] else " (unverified)")
                    L.append(f"| {_cell(r['name'])} | {r['category']} | {_cell(price)} | "
                             + " | ".join("x" if r["features"][c] else "" for c in cols)
                             + f" | [link]({r['source_url']}) |")
            if scan.get("filtered_not_relevant"):
                L += ["", "Filtered out as not serving this pain's core scenario: "
                      + ", ".join(f"{_cell(x['name'])} ([source]({x['source_url']}))"
                                  for x in scan["filtered_not_relevant"])]
            L += ["", "Differentiation gaps (from 1-2 star competitor reviews):"]
            if not scan["gaps"]:
                L.append("- none verified")
            for g in scan["gaps"]:
                L.append(f"- {g['gap']} ({g['competitor']}): \"{_cell(g['quote'])}\" [source]({g['source_url']})")
            if scan["coverage"] == "none_found_after_adequate_search":
                L.append("- Note: no competitor found after the search; this is not proof of an open market.")
        L.append("")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(L), encoding="utf-8")
    return path
