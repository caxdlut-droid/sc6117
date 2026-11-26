"""Claim checking for generated copy (M9 landing page, M10 pitch). Pure functions.

Rule from the workflow: every data point in generated material must trace back to a
stored fact (the "ledger"); anything that cannot is either labelled as an assumption
or left out. The LLM writes sentences and cites fact ids; code decides whether the
citation is real and whether every number in the sentence appears in a cited fact."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

_NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(?:\s*(%|k\b|m\b))?", re.I)


@dataclass
class Fact:
    """One atomic, sourced data point. `source_url` is a link for external evidence or a
    pseudo-source such as "M3 score (computed)"; `computed_from` lists input fact ids or
    item ids so derived numbers can be audited."""
    id: str
    kind: str              # evidence | metric | competitor | gap | fit | traction | hypothesis
    text: str
    source_url: str = ""
    value: float | str | None = None
    computed_from: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def numbers_in(text: str) -> set[str]:
    """Numbers in a sentence, normalised ("1,200" -> "1200", "45%" -> "45")."""
    out = set()
    for m in _NUM.finditer(text or ""):
        n = m.group(1).replace(",", "")
        if "." in n:
            n = n.rstrip("0").rstrip(".")
        out.add(n)
    return out


def _fact_numbers(f: Fact) -> set[str]:
    nums = numbers_in(f.text)
    if isinstance(f.value, (int, float)):
        v = float(f.value)
        nums |= {str(int(v)) if v.is_integer() else str(v).rstrip("0").rstrip("."),
                 str(round(v)), f"{v:.1f}".rstrip("0").rstrip("."),
                 str(round(v * 100)) if 0 < v <= 1 else ""}
    elif isinstance(f.value, str):
        nums |= numbers_in(f.value)
    nums.discard("")
    return nums


# Small counting words that read naturally ("one platform", "3 options") are fine
# when they are not presented as data; we only allow 0/1 without a citation.
_TRIVIAL = {"0", "1"}


def check_claim(text: str, fact_ids: list[str], ledger: dict[str, Fact]) -> dict:
    """Return {"text", "fact_ids" (valid only), "status", "unsupported_numbers"}.
    status: supported | unsupported_number | no_fact"""
    valid = [i for i in dict.fromkeys(fact_ids or []) if i in ledger]
    allowed = set().union(*(_fact_numbers(ledger[i]) for i in valid)) if valid else set()
    bad = sorted(n for n in numbers_in(text) if n not in allowed and n not in _TRIVIAL)
    if bad:
        status = "unsupported_number"
    elif not valid:
        status = "no_fact"
    else:
        status = "supported"
    return {"text": text, "fact_ids": valid, "status": status, "unsupported_numbers": bad}


def audit(claims: list[dict]) -> dict:
    """Counts for Evaluation.pdf: the unit is one atomic claim (sentence/bullet)."""
    n = len(claims)
    by = {s: sum(c["status"] == s for c in claims)
          for s in ("supported", "no_fact", "unsupported_number")}
    linked = sum(bool(c.get("has_link")) for c in claims)
    return {"claims": n, **by, "with_external_link": linked,
            "supported_rate": round(by["supported"] / n, 3) if n else None}
