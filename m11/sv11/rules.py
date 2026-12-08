"""Deterministic part of M11: evidence features, confidence gates and output validation.

The model picks the verdict; these rules never change it. They only
  * cap confidence when the evidence base is thin (gates G1-G3),
  * reject outputs that cite evidence IDs that do not exist or lack a pivot target (G4-G5).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

VERDICTS = ("proceed", "pivot", "drop")
CONFIDENCES = ("low", "medium", "high")
RANK = {c: i for i, c in enumerate(CONFIDENCES)}

# --- thresholds (pre-register these before looking at test-set results) ---
MIN_ITEMS = 3          # G1: fewer typed evidence items than this -> cap at low
MIN_SOURCES = 2        # G1: fewer distinct sources than this -> cap at low
SELF_REPORT_CAP = "medium"  # G1b: only the founder's own report -> cap at medium
GO_HIGH_MIN_PAY = 1    # G2: high-confidence proceed needs >=1 positive payment signal ...
GO_HIGH_MIN_PAIN = 2   #     ... and >=2 pain items (or >=3 distinct sources)
KILL_HIGH_MIN_ITEMS = 4  # G3: high-confidence drop needs >=4 items and a no-demand signal
RECENT_YEAR = 2024


@dataclass
class Features:
    n_items: int
    n_sources: int
    self_report_only: bool
    pay_pos: int
    pay_neg: int
    pain: int
    alternatives: int
    market: int
    recent_share: float | None
    ids: set[str] = field(default_factory=set)

    def as_dict(self) -> dict:
        d = self.__dict__.copy(); d.pop("ids"); return d


def _source_key(src: str | None) -> str:
    s = (src or "").strip()
    # "Reddit r/SaaS" and "Reddit r/stripe" count as different communities; "G2 Xero" per product
    return s.lower()


def _year(date: str | None) -> int | None:
    m = re.search(r"(20\d\d)", date or "")
    return int(m.group(1)) if m else None


def features(case: dict) -> Features:
    ev = case["evidence"]
    typed = [e for e in ev if e["type"] != "Founder self-report"]
    t = lambda e: e["type"] or ""
    years = [y for y in (_year(e.get("date")) for e in typed) if y]
    return Features(
        n_items=len(typed),
        n_sources=len({_source_key(e["source"]) for e in typed}),
        self_report_only=len(typed) == 0,
        pay_pos=sum("Willingness to pay" in t(e) and "negative" not in t(e) for e in typed),
        pay_neg=sum("negative" in t(e) for e in typed),
        pain=sum("Pain point" in t(e) for e in typed),
        alternatives=sum("Alternative" in t(e) for e in typed),
        market=sum("Market response" in t(e) for e in typed),
        recent_share=(sum(y >= RECENT_YEAR for y in years) / len(years)) if years else None,
        ids={e["id"] for e in ev},
    )


def _cap(conf: str, cap: str) -> str:
    return conf if RANK[conf] <= RANK[cap] else cap


def apply_gates(verdict: str, conf: str, f: Features) -> tuple[str, list[str]]:
    """Return (final_confidence, list of gate notes). Verdict is never changed."""
    notes = []
    new = conf
    if f.self_report_only:
        c2 = _cap(new, SELF_REPORT_CAP)
        if c2 != new: notes.append(f"G1b: founder self-report only. Confidence capped at {SELF_REPORT_CAP}")
        new = c2
    elif f.n_items < MIN_ITEMS or f.n_sources < MIN_SOURCES:
        c2 = _cap(new, "low")
        if c2 != new: notes.append(f"G1: {f.n_items} items from {f.n_sources} sources. Confidence capped at low.")
        new = c2
    if verdict == "proceed" and new == "high" and not f.self_report_only:
        if not (f.pay_pos >= GO_HIGH_MIN_PAY and (f.pain >= GO_HIGH_MIN_PAIN or f.n_sources >= 3)):
            new = "medium"; notes.append("G2: high-confidence proceed needs payment and corroborating evidence. Capped at medium.")
    if verdict == "drop" and new == "high" and not f.self_report_only:
        if not (f.n_items >= KILL_HIGH_MIN_ITEMS and (f.alternatives >= 2 or f.pay_neg >= 1 or f.market >= 2)):
            new = "medium"; notes.append("G3: high-confidence drop needs stronger evidence against demand. Capped at medium.")
    return new, notes


def language_errors(out: dict) -> list[str]:
    if re.search(r"[\u3400-\u9fff]", json.dumps(out, ensure_ascii=False)):
        return ["Write the response in English."]
    return []


def validate(out: dict, f: Features) -> list[str]:
    """Problems that make an output unusable (G4-G5). Empty list = valid."""
    errs = language_errors(out)
    if out.get("verdict") not in VERDICTS: errs.append(f"Invalid verdict: {out.get('verdict')}")
    if out.get("confidence") not in CONFIDENCES: errs.append(f"Invalid confidence: {out.get('confidence')}")
    reasons = out.get("reasons") or []
    if not reasons: errs.append("Supply at least one reason.")
    cited = []
    for part in ("reasons", "counter_evidence"):
        for r in out.get(part) or []:
            ids = r.get("evidence_ids") or []
            if part == "reasons" and not ids: errs.append("A reason lacks an evidence ID.")
            cited += ids
    cited += out.get("pivot_evidence_ids") or []
    bad = sorted({i for i in cited if i not in f.ids})
    if bad: errs.append(f"Unknown evidence IDs: {', '.join(bad)}")
    if out.get("verdict") == "pivot":
        if not (out.get("pivot_target") or "").strip(): errs.append("Provide a direction to revisit for a pivot.")
        if not out.get("pivot_evidence_ids"): errs.append("Cite evidence for the pivot direction.")
    elif out.get("pivot_target") is not None or out.get("pivot_evidence_ids"):
        errs.append("For proceed or drop, set pivot_target to null and pivot_evidence_ids to [].")
    return errs


def fabricated_ids(out: dict, f: Features) -> list[str]:
    cited = []
    for part in ("reasons", "counter_evidence"):
        for r in out.get(part) or []: cited += r.get("evidence_ids") or []
    cited += out.get("pivot_evidence_ids") or []
    return sorted({i for i in cited if i not in f.ids})
