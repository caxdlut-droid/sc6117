"""Data access for the Streamlit app. Plain sqlite + json only (no streamlit / pydantic),
so it can be tested offline. Everything shown in the UI comes from stored evidence."""
from __future__ import annotations

import json
from collections import Counter

from .db import Database


def _j(s: str | None):
    return json.loads(s) if s else None


def funnel(db: Database) -> dict:
    one = lambda sql: db.query(sql)[0]["n"]
    return {
        "raw_posts": one("SELECT COUNT(*) n FROM raw_posts"),
        "passed_prefilter": one("SELECT COUNT(*) n FROM pain_items WHERE stage!='prefilter'"),
        "screened_as_complaint": one("SELECT COUNT(*) n FROM pain_items WHERE stage='extract'"),
        "extracted_pain": one("SELECT COUNT(*) n FROM pain_items WHERE stage='extract' "
                              "AND excluded_reason!='not_pain_point'"),
        "quote_verified": one("SELECT COUNT(*) n FROM pain_items WHERE quote_verified=1"),
        "accepted": one("SELECT COUNT(*) n FROM pain_items WHERE accepted=1"),
        "clusters": one("SELECT COUNT(*) n FROM clusters"),
        "scored": one("SELECT COUNT(*) n FROM scores"),
        "fit_results": one("SELECT COUNT(*) n FROM fit_results"),
        "competitor_scans": one("SELECT COUNT(*) n FROM gaps"),
        "landing_pages": one("SELECT COUNT(*) n FROM landing_pages"),
        "pitches": one("SELECT COUNT(*) n FROM pitches"),
    }


def _cluster_map(db: Database) -> dict:
    m = {}
    for c in db.query("SELECT * FROM clusters"):
        for iid in json.loads(c["member_ids"]):
            m[iid] = {"cluster_id": c["cluster_id"], "theme_id": c["theme_id"],
                      "canonical_pain": c["canonical_pain"]}
    return m


def pain_rows(db: Database, include_rejected: bool = False) -> list[dict]:
    cmap = _cluster_map(db)
    where = "p.stage='extract'" + ("" if include_rejected else " AND p.accepted=1")
    rows = db.query(
        "SELECT p.item_id, p.accepted, p.quote_verified, p.verify_method, p.excluded_reason, p.data, "
        "r.platform, r.post_date, r.source_url, r.text FROM pain_items p "
        f"JOIN raw_posts r ON r.item_id=p.item_id WHERE {where}")
    out = []
    for r in rows:
        d = _j(r["data"]) or {}
        c = cmap.get(r["item_id"], {})
        out.append({
            "item_id": r["item_id"], "platform": r["platform"],
            "date": (r["post_date"] or "")[:10], "status": "accepted" if r["accepted"] else r["excluded_reason"],
            "summary": d.get("pain_summary", ""), "quote": d.get("quote", ""),
            "pain_type": d.get("pain_type", ""), "wtp": d.get("willingness_to_pay_signal", ""),
            "verify": r["verify_method"], "source_url": r["source_url"],
            "cluster_id": c.get("cluster_id", ""), "theme_id": c.get("theme_id", ""),
            "canonical_pain": c.get("canonical_pain", ""), "original_text": r["text"],
        })
    return out


def score_rows(db: Database) -> list[dict]:
    rows = [json.loads(r["data"]) for r in db.query("SELECT data FROM scores")]
    return sorted(rows, key=lambda r: r.get("rank", 10**6))


def idea_cards(db: Database) -> list[dict]:
    scores = {r["cluster_id"]: r for r in score_rows(db)}
    gaps = {r["cluster_id"]: json.loads(r["data"]) for r in db.query("SELECT cluster_id, data FROM gaps")}
    comps: dict[str, list] = {}
    for r in db.query("SELECT cluster_id, data FROM competitors"):
        comps.setdefault(r["cluster_id"], []).append(json.loads(r["data"]))
    cards = []
    for r in db.query("SELECT data FROM fit_results"):
        f = json.loads(r["data"])
        cid = f["cluster_id"]
        f["score_detail"] = scores.get(cid, {})
        f["competitors"] = comps.get(cid, [])
        f["scan"] = gaps.get(cid)
        cards.append(f)
    return sorted(cards, key=lambda f: f.get("rank", 10**6))


def eval_metrics(db: Database) -> dict:
    ext = db.query("SELECT quote_verified, verify_method, excluded_reason FROM pain_items "
                   "WHERE stage='extract' AND excluded_reason!='not_pain_point'")
    methods = Counter(r["verify_method"] for r in ext)
    reasons = Counter(r["excluded_reason"] for r in ext if r["excluded_reason"])
    ann = [json.loads(r["data"]) for r in db.query("SELECT data FROM annotations")]
    fits = [json.loads(r["data"]) for r in db.query("SELECT data FROM fit_results")]
    comps = [json.loads(r["data"]) for r in db.query("SELECT data FROM competitors")]
    gaps = [json.loads(r["data"]) for r in db.query("SELECT data FROM gaps")]
    clusters = db.query("SELECT member_ids, outlier_ids FROM clusters")
    sizes = [len(json.loads(c["member_ids"])) for c in clusters]
    n = len(ext)
    return {
        "extracted_pain": n,
        "quote_verified": sum(r["quote_verified"] for r in ext),
        "quote_verified_rate": (sum(r["quote_verified"] for r in ext) / n) if n else None,
        "verify_methods": dict(methods),
        "exclusion_reasons": dict(reasons),
        "annotations": len(ann),
        "annotations_downgraded": sum(bool(a.get("downgraded")) for a in ann),
        "clusters": len(clusters),
        "singleton_clusters": sum(s == 1 for s in sizes),
        "outliers_removed": sum(len(json.loads(c["outlier_ids"])) for c in clusters),
        "fit_assessed": len(fits),
        "fit_citation_downgrades": sum(len(f.get("citation_downgrades", [])) for f in fits),
        "competitors_found": len(comps),
        "prices_unverified": sum(str(c.get("pricing_summary", "")).startswith("unverified") for c in comps),
        "prices_not_published": sum(c.get("pricing_summary") == "not published" for c in comps),
        "verified_gaps": sum(len(g.get("gaps", [])) for g in gaps),
        "coverage": dict(Counter(g["coverage"] for g in gaps)),
    }


def landing_rows(db: Database, cluster_id: str) -> list[dict]:
    return [json.loads(r["data"]) for r in db.query(
        "SELECT data FROM landing_pages WHERE cluster_id=? ORDER BY variant DESC", (cluster_id,))]
