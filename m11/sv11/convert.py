"""Convert an M1-M5 report snapshot into the case format that the frozen M11 v3 prompt reads.

Input: the report JSON (GET /api/reports/{id} -> "report", or md_report.parse for this trial).
Output: {"case_id", "idea", "context", "evidence": [{id, type, source, date, text, original, url}]}.
The url is for the UI only; the prompt renderer does not show it.

Rules:
  * Evidence ids are the report's own ids (cluster ids, item ids), so every id M11 cites can be
    traced back to a quote and link in the report. Competitor, gap and caveat rows get derived ids
    (M5-1, C001-G1, C001-N1).
  * Evidence types use the vocabulary of the development cases, because rules.features() counts
    them: Pain point, Willingness to pay, Alternative, Market response, Competitor gap. Report
    caveats get their own type so they do not change the confidence gates.
  * Nothing is summarised by an LLM; every text is built from numbers and quotes in the report.
  * Pains that match the idea come first.
  * 1.3: competitors come only from the pains that state the idea's problem (else the top pain),
    at most 5, direct ones first; a caveat repeated across pains ("direct competitor(s) already
    serve this pain", "give no payment signal") is kept once. With 1.2 every selected pain's
    scan was merged (15-20 "Alternative" rows) and M11 chose drop for all 10 ideas of the
    end-to-end evaluation (2026-12-08), reading the idea's market as crowded by products that
    belonged to neighbouring pains.
  * 1.4: the report's complaints about existing products (M3 "product" clusters, listed apart
    from the pains since M1-M5 put customer problems first) are passed as "Competitor gap"
    evidence, at most 3 clusters with one quote each. Without them M11 saw many competitors
    and no sign that their users are unhappy, which its rules read as a served market (drop). Founder fit (M4) is left out on purpose: M11 judges
    demand and the market from evidence, and the founder's fit is reported separately by M4."""
from __future__ import annotations

import re

CONVERTER_VERSION = "1.4"

PAY_TYPE = {"explicit_wtp": "Willingness to pay", "current_spend": "Willingness to pay",
            "workaround": "Alternative", "switching_intent": "Market response"}
EVIDENCE_BASE = "Startup Validator M2-M3 evidence base"
PAY_MEANING = {"explicit_wtp": "says they would pay", "current_spend": "already pays for an existing product",
               "workaround": "uses a workaround", "switching_intent": "says they are switching or looking for an alternative",
               "none": "no payment signal"}


def _competitor_key(name: str) -> str:
    """'tricount: Split & Settle Bills' and 'tricount' are one product; so are 'Splid' and
    'Splid – Split group bills'. Key on the name before a ':' or a dash, case-folded."""
    return re.split(r"\s*[:–—-]\s+", name, maxsplit=1)[0].strip().casefold()


def _cut(text: str, n: int = 300) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _cluster_text(cid: str, pain: str, sc: dict, flags: list[str]) -> str:
    parts = [f"Cluster {cid}: {pain}"]
    if sc.get("n_authors") is not None:
        share = f" of {sc['n_sample']} authors in the sample" if sc.get("n_sample") else " authors"
        parts.append(f"{sc['n_authors']}{share} describe it"
                     + (f", on {sc['n_platforms']} platform(s)." if sc.get("n_platforms") else "."))
    pb = sc.get("payment_breakdown")
    if pb:
        parts.append(f"Payment evidence among these authors: {pb.get('already_paying', 0)} already pay, "
                     f"{pb.get('stated_wtp', 0)} say they would pay, {pb.get('indirect', 0)} show a workaround "
                     f"or switching intent, {pb.get('none', 0)} give no payment signal.")
    if flags:
        parts.append(f"Report flags: {', '.join(flags)}.")
    return " ".join(parts)


# caveats left out by converter 1.1; only used by the ablation (tools/ablation.py)
REPEATED_CAVEATS = ("direct competitor(s) already serve this pain", "give no payment signal at all")


LEGACY_1_2 = {"competitors_from": "all", "max_competitors": None, "caveats_once": False, "product_complaints": 0}
LEGACY_1_3 = {"product_complaints": 0}


def report_to_case(report: dict, case_id: str, *, max_pains: int = 4, quotes_per_pain: int = 4,
                   gaps_per_pain: int = 2, dedupe_competitors: bool = True,
                   skip_repeated_caveats: bool = False, competitors_from: str = "idea",
                   max_competitors: int | None = 5, caveats_once: bool = True,
                   product_complaints: int = 3) -> dict:
    """The flags exist to reproduce earlier converter versions for the ablation:
    1.0 = dedupe off, skip off; 1.1 = dedupe on, skip on; 1.2 = dedupe on, skip off, **LEGACY_1_2;
    1.3 = dedupe on, competitors from the idea's pains (max 5), repeated caveats once,
    product_complaints=0; 1.4 (default) = 1.3 + up to 3 product-complaint clusters."""
    idea = report.get("idea") or {}
    ic = report.get("idea_check") or {}
    matched = list(ic.get("matched_cluster_ids") or [])
    pains = sorted(report.get("pains") or [],
                   key=lambda p: (p["fit"]["cluster_id"] not in matched, p["fit"].get("evidence_rank") or 10**6))
    pains = pains[:max_pains]
    shown = {p["fit"]["cluster_id"] for p in pains}
    idea_pains = {p["fit"]["cluster_id"] for p in pains if p["fit"]["cluster_id"] in matched} \
        or {p["fit"]["cluster_id"] for p in pains[:1]}
    seen_caveats: set[str] = set()
    ev: list[dict] = []

    # matched clusters that are not among the selected pains: one summary row each
    for r in ic.get("nearest") or []:
        if r["relation"] == "same_problem" and r["cluster_id"] not in shown:
            ev.append({"id": r["cluster_id"], "type": "Pain point", "source": EVIDENCE_BASE, "date": None,
                       "text": _cluster_text(r["cluster_id"], r["canonical_pain"], {"n_authors": r["n_authors"]},
                                             r.get("flags") or []) + " This cluster states the idea's problem."})

    competitors: dict[str, dict] = {}
    for p in pains:
        f, sc, scan = p["fit"], p.get("score") or {}, p.get("competitor_scan") or {}
        cid = f["cluster_id"]
        relation = "states the idea's problem" if cid in matched else "is a related pain in the same market"
        ev.append({"id": cid, "type": "Pain point", "source": EVIDENCE_BASE, "date": None,
                   "text": _cluster_text(cid, f.get("canonical_pain", ""), sc, f.get("flags") or [])
                   + f" This cluster {relation}."})
        for e in (sc.get("evidence") or [])[:quotes_per_pain]:
            sig = e.get("payment_signal") or "none"
            ev.append({"id": e["item_id"], "type": PAY_TYPE.get(sig, "Pain point"), "source": e.get("platform") or "unknown",
                       "date": e.get("post_date"),
                       "text": f"A user post in cluster {cid}. Payment signal: {PAY_MEANING.get(sig, sig)}.",
                       "original": _cut(e.get("quote", "")), "url": e.get("source_url") or None})
        rows = (scan.get("matrix") or {}).get("rows") or []
        if competitors_from == "idea" and cid not in idea_pains:
            rows = []
        for r in rows:
            key = _competitor_key(r["name"]) if dedupe_competitors else r["name"]
            c = competitors.setdefault(key, {"row": r, "pains": []})
            if cid not in c["pains"] or not dedupe_competitors:
                c["pains"].append(cid)
        for k, g in enumerate((scan.get("gaps") or [])[:gaps_per_pain], 1):
            ev.append({"id": f"{cid}-G{k}", "type": "Competitor gap", "source": f"{g.get('competitor', 'competitor')} review",
                       "date": None, "text": f"Unmet need in a 1-2 star competitor review: {g['gap']}",
                       "original": _cut(g.get("quote", "")), "url": g.get("source_url") or None})
        # caveats are kept: removing the repeated ones entirely (converter 1.1) turned a stable drop
        # into a stable proceed on both example reports (real run, 2026-12-02). 1.3 keeps each
        # repeated caveat once, so the counter-evidence stays but is not counted four times.
        notes = []
        for n in p.get("counter_evidence") or []:
            kind = next((x for x in REPEATED_CAVEATS if x in n), None)
            if kind and (skip_repeated_caveats or (caveats_once and kind in seen_caveats)):
                continue
            if kind:
                seen_caveats.add(kind)
            notes.append(n)
        for k, note in enumerate(notes, 1):
            ev.append({"id": f"{cid}-N{k}", "type": "Report caveat", "source": "Startup Validator report caveat",
                       "date": None, "text": f"Counter-evidence computed by the report for {cid}: {note}"})

    for pc in (report.get("product_complaints") or [])[:product_complaints]:
        cid = pc.get("cluster_id")
        if not cid or cid in shown or any(e["id"] == cid for e in ev):
            continue
        q = (pc.get("evidence") or [{}])[0]
        plat = f", on {pc['n_platforms']} platform(s)" if pc.get("n_platforms") else ""
        ev.append({"id": cid, "type": "Competitor gap", "source": EVIDENCE_BASE, "date": q.get("post_date"),
                   "text": f"Cluster {cid}: {pc.get('canonical_pain', '')}. {pc.get('n_authors', '?')} authors "
                           f"complain about an existing product here{plat}: users of current tools say they fail them.",
                   "original": _cut(q.get("quote", "")), "url": q.get("source_url") or None})

    chosen = list(competitors.values())
    if max_competitors is not None:          # direct competitors first, then substitutes
        chosen = sorted(chosen, key=lambda c: c["row"].get("category") != "direct")[:max_competitors]
    for n, c in enumerate(chosen, 1):
        r = c["row"]
        ev.append({"id": f"M5-{n}", "type": "Alternative", "source": "M5 competitor scan", "date": None,
                   "text": f"{r['name']} is a {r.get('category', 'listed')} competitor for {', '.join(c['pains'])}. "
                           f"Listed price: {r.get('price') or 'not published'}.",
                   "url": r.get("source_url") or None})

    context = "; ".join(x for x in [
        f"Target customer: {idea['target_customer']}" if idea.get("target_customer") else "",
        f"Problem as stated by the founder: {idea['problem']}" if idea.get("problem") else "",
        f"Evidence check by M1-M5: {ic['verdict']}" if ic.get("verdict") else ""] if x)
    return {"case_id": case_id, "blind_id": case_id, "split": "m1_m5_trial", "group": "m1_m5_report",
            "idea": idea.get("solution") or idea.get("problem") or "Idea not stated in the report",
            "context": context, "evidence": ev}
