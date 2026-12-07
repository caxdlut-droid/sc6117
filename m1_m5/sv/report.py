"""Markdown validation report. Every factual line carries its source link and quote;
anything without verifiable support is counted as unsupported, not hidden."""
from __future__ import annotations

from urllib.parse import urlparse

import json
from collections import Counter
from pathlib import Path

from datetime import datetime, timezone

from .db import Database
from .m1_idea import latest_idea
from .m1_profile import load_profile
from .m3_score import product_complaints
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
        "duplicates_skipped": status.get("duplicate", 0),
        "collection_failures": collection_failures(db),
        "structure_errors": status.get("structure_error", 0)
                            + sum(a.get("status") == "structure_error" for a in ann)
                            + sum(f.get("status") == "structure_error" for f in fits),
    }


def collection_failures(db: Database) -> list[dict]:
    """Source calls that failed in the latest collect run(s): a coverage gap, not silence."""
    return db.query("SELECT run_at, source, target, error FROM collect_log WHERE error != '' ORDER BY id")


VERDICT_TEXT = {
    "supported": "Collected evidence covers this problem (at least one cluster stating it has no low_evidence flag).",
    "weak_evidence": "Matching clusters exist, but all are flagged low_evidence: treat the problem as unproven.",
    "no_matching_evidence": "No cluster in this sample matches the problem. This is a coverage gap of the sample, "
                            "not proof that nobody has the problem: collect with queries closer to the idea.",
    "no_problem_stated": "The idea has no problem statement yet, so it could not be checked.",
    "no_scores": "Run `score` first.",
}


def counter_evidence(f: dict, sc: dict, scan: dict | None) -> list[str]:
    """Reasons to doubt the pain or the fit, all derived from stored numbers (plan: the report
    lists counter-evidence and evidence gaps)."""
    out = []
    flags = set(f.get("flags", []))
    if "low_evidence" in flags:
        out.append(f"Low evidence: {sc.get('n_authors')} author(s) on {sc.get('n_platforms')} platform(s) "
                   "(needs >= 5 authors on >= 2 platforms).")
    if "single_platform" in flags:
        out.append("All evidence comes from one platform; it may reflect that platform's audience only.")
    if "stale" in flags:
        out.append("Most evidence is older than 2 years.")
    pb = sc.get("payment_breakdown") or {}
    n = sum(pb.values())
    if n:
        direct = pb.get("already_paying", 0) + pb.get("stated_wtp", 0)
        if direct == 0:
            out.append(f"No author says they pay or would pay ({pb.get('indirect', 0)} indirect signal(s) only).")
        elif pb.get("none", 0) / n >= 0.5:
            out.append(f"{pb['none']} of {n} authors give no payment signal at all.")
    stab = sc.get("top_k_stability")
    if stab is not None and stab < 1:
        out.append(f"Rank is sensitive to the score weights: in the top-5 for only {stab:.0%} of weight variants.")
    if f.get("hours_gap") is not None and f["hours_gap"] > 0:
        out.append(f"Estimated build time exceeds available time by {f['hours_gap']:g} h.")
    for d, v in (f.get("dimensions") or {}).items():
        if v["score"] <= 1:
            out.append(f"Weak founder fit on {d} ({v['score']}/4).")
    if scan:
        if scan["n_direct"]:
            names = [r["name"] for r in scan["matrix"]["rows"] if r["category"] == "direct"]
            out.append(f"{scan['n_direct']} direct competitor(s) already serve this pain: {', '.join(names)}.")
        if scan["coverage"] == "insufficient_coverage":
            out.append("Competitor search coverage was insufficient (too few queries or sources); "
                       "competitors may be missing.")
        if "web" not in scan.get("sources", []):
            out.append("No web search results were read; only app stores were checked for competitors.")
    else:
        out.append("No competitor scan for this pain yet.")
    return out


def _date(e: dict) -> str:
    return e.get("post_date") or "date unknown"


def coverage_lines(cov: dict | None, idea: dict | None) -> list[str]:
    """Auto-collect outcome (web app validation). Insufficient coverage is stated, not an error."""
    if not cov or not idea or cov.get("idea_version") != idea.get("version"):
        return []
    L = ["## Evidence coverage (auto-collect)", ""]
    if cov["status"] == "covered":
        return L + [f"The existing evidence already covers this idea ({cov.get('reason')}); nothing new was collected.", ""]
    L.append(f"Collected because: {cov.get('reason') or '-'}. Rounds: {cov.get('round')} of {cov.get('max_rounds')}; "
             f"posts found for this idea: {cov.get('found')} (target {cov.get('target')}), new in the database: "
             f"{cov.get('new_posts')}.")
    if cov["status"] == "insufficient":
        L += ["", "**Evidence coverage insufficient (证据覆盖不足).** " + (cov.get("note") or "")]
    L += ["", "| source | posts found | new | failed requests |", "|---|---|---|---|"]
    for k, v in (cov.get("sources") or {}).items():
        L.append(f"| {k} | {v['found']} | {v['new']} | {v['errors']} |")
    if cov.get("idea_type"):
        L += ["", f"Idea type (chosen by the LLM from a fixed list; it decides which sources code searches): "
                  f"`{cov['idea_type']}`. Web search: {cov.get('search_provider') or '-'}; search snippets are never "
                  f"used as evidence, only the text of the fetched page."]
    for q in cov.get("queries") or []:
        L.append("")
        extra = ""
        if q.get("subreddits") or q.get("stackexchange_sites") or q.get("web_queries"):
            extra = (f"; Reddit {', '.join('r/' + x for x in q.get('subreddits') or []) or '-'}"
                     f"; Stack Exchange {', '.join(q.get('stackexchange_sites') or []) or '-'}"
                     f"; web {', '.join(q.get('web_queries') or []) or '-'}")
        L.append(f"- Round {q['round']} search terms (chosen by the LLM; it decides only where to search): "
                 f"Hacker News {', '.join(q['hn_queries']) or '-'}; app stores {', '.join(q['app_search_terms']) or '-'}; "
                 f"category {q.get('app_category') or '-'}{extra}.")
    read = [pg for pg in cov.get("pages") or [] if pg.get("posts")]
    if read:
        L.append(f"- Web pages read ({len(read)} with posts, {len(cov['pages'])} tried): " + "; ".join(
            f"[{_cell(urlparse(pg['url']).netloc)}]({pg['url']}) {pg['kind']} {pg['posts']}" for pg in read[:15]))
    if cov.get("apps"):
        L.append("- Apps found by the store search: " + "; ".join(
            f"{a['store']} [{_cell(a.get('name') or a['app_id'])}]({a['url']})" if a.get("url") else
            f"{a['store']} {a['app_id']}" for a in cov["apps"]))
    for m in cov.get("messages") or []:
        L.append(f"- {m}")
    if cov.get("verdict_after"):
        L.append(f"- Evidence check after collecting: `{cov['verdict_after']}`.")
    return L + [""]


PROBE_STATUS = {"answered": "answered", "inconclusive": "inconclusive", "no_evidence": "no evidence found",
                "failed": "failed"}


def probe_lines(pr: dict | None, idea: dict | None) -> list[str]:
    """The agent step: questions the first analysis left open, what was searched, the answer."""
    if not pr or not idea or pr.get("idea_version") != idea.get("version"):
        return []
    L = ["## Follow-up questions (agent step)", "",
         "After the first analysis the LLM read the evidence summary and asked what is still unknown; "
         "code searched for each question, re-ran the analysis on the new posts, and the answer below "
         "uses only the verified quotes found for that question."]
    if pr.get("status") == "failed":
        return L + ["", f"The questions could not be planned ({pr.get('error') or 'model error'}); the report "
                        "uses the first analysis.", ""]
    if not pr.get("questions"):
        return L + ["", "Nothing needed checking.", ""]
    for q in pr["questions"]:
        src = ", ".join(f"{k} {v['found']}" for k, v in (q.get("sources") or {}).items()) or "-"
        terms = q.get("hn_queries", []) + q.get("web_queries", []) + [f"r/{x}" for x in q.get("subreddits", [])] \
            + [f"{x}.stackexchange" for x in q.get("stackexchange_sites", [])]
        L += ["", f"### {q['id']} ({q['kind']}): {q['question']}", "",
              f"- Why: {q.get('why') or '-'}" + (f" (pains {', '.join(q['cluster_ids'])} of the first analysis)"
                                                 if q.get("cluster_ids") else ""),
              f"- Searched: {'; '.join(terms) or '-'}. Posts found: {q.get('collected', 0)} ({src}); "
              f"accepted as pain items: {q.get('accepted', 0)}.",
              f"- **{PROBE_STATUS.get(q.get('status'), q.get('status') or 'not answered')}**: {q.get('answer') or '-'}"]
        for c in q.get("cited") or []:
            L.append(f"  - [{c['item_id']}]({c['source_url']}) ({c['platform']}) \"{_cell(c['quote'])}\"")
        if q.get("clusters"):
            L.append("- Where the new items landed: " + "; ".join(
                f"{c['cluster_id']} {_cell(c['canonical_pain'])} ({c['items']})" for c in q["clusters"]))
    for m in pr.get("messages") or []:
        L.append(f"- {m}")
    return L + [""]


def build_report(db: Database, path: str = "outputs/report.md") -> str:
    t = traceability(db)
    idea = latest_idea(db)
    L = ["# Startup Validator report (M1-M5)", "",
         f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"
         + (f" for idea version {idea['version']}." if idea else "; no idea recorded."), ""]
    L += ["## Idea (M1)", ""]
    if idea:
        for k in ("target_customer", "problem", "solution"):
            L.append(f"- {k.replace('_', ' ').capitalize()}: {idea.get(k) or 'unknown'}")
        chk = db.get_json("meta", "key", "idea_check") or {}
        if chk.get("idea_version") == idea["version"]:
            L += ["", f"**Evidence check: `{chk['verdict']}`.** {VERDICT_TEXT.get(chk['verdict'], '')}"]
            L += ["", f"{len(chk.get('matched_cluster_ids', []))} cluster(s) state the idea's problem, "
                      f"{chk.get('matched_authors', 0)} independent author(s) in total "
                      f"(judged by {chk.get('method', 'embedding')} among {chk.get('candidates', '?')} candidates)."]
            if chk.get("nearest"):
                L += ["", "| cluster | relation | evidence score (rank) | authors | flags | pain | why |",
                      "|---|---|---|---|---|---|---|"]
                for m in chk["nearest"]:
                    L.append(f"| {m['cluster_id']} | {m.get('relation', '-')} | {m['evidence_score']} (#{m['evidence_rank']}) | "
                             f"{m['n_authors']} | {', '.join(m['flags']) or '-'} | {_cell(m['canonical_pain'])} | "
                             f"{_cell(m.get('reason', ''))} |")
        else:
            L += ["", "_Evidence check not run for this idea version (run `idea-check` after `score`)._"]
    else:
        L.append("_No idea recorded. Run `python run.py idea --text \"...\"`._")
    L.append("")
    L += coverage_lines(db.get_json("meta", "key", "evidence_coverage"), idea)
    L += probe_lines(db.get_json("meta", "key", "probes"), idea)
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
          f"- Duplicate posts skipped (same text): {t['duplicates_skipped']}",
          f"- Outputs that failed the schema twice (manual review): {t['structure_errors']}", ""]
    if t["collection_failures"]:
        L += ["**Collection gaps** (these sources failed, so the sample does not cover them):", ""]
        L += [f"- {x['source']} `{_cell(x['target'])}`: {_cell(x['error'])}" for x in t["collection_failures"]]
        L.append("")

    sens = db.get_json("meta", "key", "m3_sensitivity")
    if sens and sens.get("mean_jaccard") is not None:
        same = sum(v["same_set"] for v in sens["variants"])
        L += [f"Weight sensitivity (each weight +/-0.1): top-5 unchanged in {same}/{len(sens['variants'])} "
              f"variants, mean Jaccard {sens['mean_jaccard']}.", ""]

    sel = load_fits(db, selected_only=True)
    if any(f.get("idea_relation") for f in sel):
        n_rel = sum(f.get("idea_relation") in ("same_problem", "related") for f in sel)
        L += [f"Pains below: {n_rel} judged by the idea check as the same problem or related to the idea"
              + ("; nothing in the sample relates to the idea, so the strongest pains are shown instead."
                 if n_rel == 0 else "; pains unrelated to the idea are left out, even when their evidence is "
                 "stronger, so fewer than five may be listed."), ""]
    for f in sel:
        sc = db.get_json("scores", "cluster_id", f["cluster_id"]) or {}
        idea_tag = " (matches your idea)" if f.get("matches_idea") else ""
        pb = sc.get("payment_breakdown") or {}
        share = (f"{sc['n_authors']} of {sc['total_authors']} authors in the sample ({sc['author_share']:.1%})"
                 if sc.get("total_authors") else f"{sc.get('n_authors')} authors")
        L += [f"## #{f['rank']} {f['canonical_pain']}{idea_tag}", "",
              f"- Combined **{f['combined']}** = evidence **{f['evidence_score']}** x fit **{f['fit_score']}** "
              f"(evidence rank {f['evidence_rank']}, top-5 stability {sc.get('top_k_stability', 0):.0%})",
              f"- Frequency: {share}; items {sc.get('n_items')}; platforms {sc.get('n_platforms')}; "
              f"flags: {', '.join(f['flags']) or 'none'}",
              (f"- Payment evidence (authors): already paying {pb.get('already_paying', 0)}, "
               f"say they would pay {pb.get('stated_wtp', 0)}, indirect (workaround / switching) "
               f"{pb.get('indirect', 0)}, no payment evidence {pb.get('none', 0)}") if pb else "- Payment evidence: n/a",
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
            L.append(f"- [{e['item_id']}] \"{_cell(e['quote'])}\" ({e['platform']}, {_date(e)}, emotion {e['emotion_intensity']}/5, "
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
            L += ["", f"Searched: {', '.join(scan['queries'])} ({', '.join(scan['sources']) or 'no source'}). "
                      "Gaps are complaints about competitors, still to be validated with target users."]
        L += ["", "**Counter-evidence and gaps**", ""]
        L += [f"- {x}" for x in counter_evidence(f, sc, scan)] or ["- none derived from the stored data"]
        L.append("")
    pc = product_complaints(db)
    if pc:
        L += ["## Complaints about existing products (gaps competitors leave open)", "",
              "These clusters complain about one existing app (bugs, paywalls, removed features...) rather than "
              "about the user's own problem, so they are not ranked as pains above. They show what users of "
              "current products dislike: possible differentiation, not proof that the problem exists.", "",
              "| cluster | evidence score (rank) | authors | complaint | example |", "|---|---|---|---|---|"]
        for c in pc:
            e = (c.get("evidence") or [{}])[0]
            ex = f"\"{_cell(e['quote'][:160])}\" [source]({e['source_url']})" if e.get("quote") else "-"
            L.append(f"| {c['cluster_id']} | {c['evidence_score']} (#{c['rank']}) | {c['n_authors']} | "
                     f"{_cell(c['canonical_pain'])} | {ex} |")
        L.append("")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(L), encoding="utf-8")
    return path
