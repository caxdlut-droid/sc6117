"""Fact ledger for one idea (cluster): every number and quote that M9 / M10 may use,
each with its source. Built from stored M3-M5 (+ M9 traction) results by code only."""
from __future__ import annotations

import json

from .core.claims import Fact
from .db import Database

DIM_LABEL = {"skills": "skills", "budget": "budget", "time": "time", "channel": "access to users"}


def _one(db: Database, table: str, cid: str) -> dict | None:
    return db.get_json(table, "cluster_id", cid)


def load_idea(db: Database, cid: str) -> dict:
    fit = _one(db, "fit_results", cid)
    score = _one(db, "scores", cid)
    if not fit or not score:
        raise SystemExit(f"{cid}: needs M3 score and M4 fit results first (run score + match).")
    comps = [json.loads(r["data"]) for r in
             db.query("SELECT data FROM competitors WHERE cluster_id=?", (cid,))]
    return {"cluster_id": cid, "fit": fit, "score": score, "competitors": comps,
            "scan": _one(db, "gaps", cid), "traction": traction(db, cid)}


def traction(db: Database, cid: str, variant: str = "system") -> dict | None:
    rows = db.query("SELECT * FROM landing_metrics WHERE cluster_id=? AND variant=? "
                    "ORDER BY id", (cid, variant))
    if not rows:
        return None
    visits = sum(r["visits"] for r in rows)
    signups = sum(r["signups"] for r in rows)
    tiers: dict[str, int] = {}
    for r in rows:
        for k, v in json.loads(r["tier_counts"] or "{}").items():
            tiers[k] = tiers.get(k, 0) + int(v)
    return {"visits": visits, "signups": signups, "tiers": tiers,
            "conversion": (signups / visits) if visits else None, "entries": len(rows)}


def build_ledger(idea: dict, max_quotes: int = 6) -> list[Fact]:
    fit, sc, cid = idea["fit"], idea["score"], idea["cluster_id"]
    pain = sc["canonical_pain"]
    ev = sc.get("evidence", [])
    item_ids = [e["item_id"] for e in ev]
    m3 = f"M3 evidence score, computed in code from {len(ev)} verified items"
    facts = [
        Fact("M1", "metric", f"{sc['n_authors']} independent authors describe this problem: {pain}",
             m3, sc["n_authors"], item_ids),
        Fact("M2", "metric", f"The complaints come from {sc['n_platforms']} platform(s)",
             m3, sc["n_platforms"], item_ids),
        Fact("M3", "metric", f"Evidence score {sc['evidence_score']} out of 100", m3,
             sc["evidence_score"], ["M1", "M4"]),
    ]
    paying = [e for e in ev if e.get("payment_signal", "none") != "none"]
    facts.append(Fact("M4", "metric",
                      f"{len(paying)} of {len(ev)} authors show a payment signal "
                      "(would pay, already pay, workaround or switching)", m3, len(paying),
                      [e["item_id"] for e in paying]))
    if "top_k_inclusion" in sc:
        pct = round(100 * sc["top_k_inclusion"])
        facts.append(Fact("M5", "metric", f"Ranks in the top 5 in {pct}% of 1000 random "
                          "re-weightings of the score", "M3 sensitivity analysis", pct))
    for n, e in enumerate(ev[:max_quotes], 1):
        facts.append(Fact(f"E{n}", "evidence", f"\"{e['quote']}\" ({e['platform']})",
                          e["source_url"], None, [e["item_id"]]))

    facts.append(Fact("F1", "fit", f"Founder fit score {fit['fit_score']} (0-1 rubric: skills, "
                      "budget, time, channel)", "M4 fit rubric, citations checked against M1 profile",
                      fit["fit_score"]))
    k = 2
    for d, v in fit.get("dimensions", {}).items():
        if v.get("score", 0) > 0 and v.get("profile_evidence"):
            facts.append(Fact(f"F{k}", "fit", f"Founder {DIM_LABEL.get(d, d)}: {v['profile_evidence']}",
                              "M1 founder profile", v["score"]))
            k += 1
    facts.append(Fact("H1", "hypothesis", f"Solution concept: {fit.get('solution_concept', '')}",
                      "M4 (hypothesis, not evidence)"))
    facts.append(Fact("H2", "hypothesis", f"Cheapest demand test: {fit.get('mvp_test', '')}",
                      "M4 (hypothesis, not evidence)"))
    for n, miss in enumerate(fit.get("missing", []), 1):
        facts.append(Fact(f"R{n}", "risk", f"Founder gap: {miss}", "M4 fit rubric"))

    for n, c in enumerate(idea.get("competitors", []), 1):
        price = c.get("pricing_quote") or c.get("pricing_summary") or "not published"
        kind = "direct competitor" if c["category"] == "direct" else "substitute"
        facts.append(Fact(f"C{n}", "competitor", f"{c['name']} ({kind}): {c.get('one_liner', '')} "
                          f"Pricing: {price}", c["source_url"]))
    scan = idea.get("scan")
    if scan:
        facts.append(Fact("C0", "competitor",
                          f"Competitor search: {scan['n_direct']} direct competitors and "
                          f"{scan['n_substitutes']} substitutes found with {len(scan['queries'])} "
                          f"queries across {', '.join(scan['sources']) or 'no sources'} "
                          f"(coverage status: {scan['coverage']})", "M5 competitor scan",
                          scan["n_direct"]))
        for n, g in enumerate(scan.get("gaps", []), 1):
            facts.append(Fact(f"G{n}", "gap", f"Unmet need in {g['app']} reviews: {g['gap']} "
                              f"(\"{g['quote']}\")", g["source_url"]))
    t = idea.get("traction")
    if t:
        facts.append(Fact("T1", "traction", f"Landing page: {t['visits']} visits, {t['signups']} "
                          "sign-ups (directional signal, not validation)", "M9 landing page log",
                          t["signups"]))
        if t["conversion"] is not None:
            pct = round(100 * t["conversion"], 1)
            facts.append(Fact("T2", "traction", f"Landing page conversion {pct:g}%",
                              "M9 landing page log (computed)", pct, ["T1"]))
        for n, (tier, cnt) in enumerate(sorted(t["tiers"].items()), 3):
            facts.append(Fact(f"T{n}", "traction", f"{cnt} sign-ups chose the price option "
                              f"\"{tier}\"", "M9 landing page log", cnt))
    return facts
