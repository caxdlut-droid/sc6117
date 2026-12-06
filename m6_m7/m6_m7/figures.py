"""Figures: every number in M6 / M7 is a dict
    {name, value, unit, source_url, quote, assumption, ...}
  - sourced:    source_url + a verbatim quote that contains the number (checked in code)
  - assumption: no source; `assumption` is True and `rationale` says why the value was chosen
  - computed:   `formula` and `inputs` (names of the figures it was computed from); it is an
                assumption as soon as any input is one.
Numbers are parsed and computed by Python; the LLM only finds and quotes them."""
from __future__ import annotations

import math
import re
import unicodedata

SCALE = {"thousand": 1e3, "k": 1e3, "million": 1e6, "mn": 1e6, "m": 1e6, "mil": 1e6, "billion": 1e9,
         "bn": 1e9, "b": 1e9, "trillion": 1e12, "tn": 1e12, "万": 1e4, "亿": 1e8}
CURRENCY = (("S$", "SGD"), ("SGD", "SGD"), ("US$", "USD"), ("USD", "USD"), ("RM", "MYR"), ("MYR", "MYR"),
            ("€", "EUR"), ("EUR", "EUR"), ("£", "GBP"), ("GBP", "GBP"), ("¥", "JPY"), ("¥", "CNY"), ("$", "$"))
NUM = r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
AMOUNT_RE = re.compile(
    r"(?P<cur>S\$|US\$|SGD|USD|RM|MYR|EUR|GBP|€|£|¥|\$)?\s?" + NUM.replace("(", "(?P<num>", 1)
    + r"\s?(?P<scale>thousand|million|billion|trillion|mn|bn|tn|mil|k|m|b|万|亿)?\b\s?(?P<pct>%|per\s?cent|percent)?",
    re.I)


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKC", text or "").replace(" ", " ")
    return re.sub(r"\s+", " ", t).strip().lower()


def parse_amount(text: str) -> dict | None:
    """First number in the text -> {value, currency, percent}. '5.92 million' -> 5920000;
    '45%' -> 0.45 with percent=True; 'S$12.50' -> 12.5 SGD. None when there is no number."""
    for m in AMOUNT_RE.finditer(unicodedata.normalize("NFKC", text or "")):
        num = m.group("num")
        if not num:
            continue
        v = float(num.replace(",", ""))
        scale = (m.group("scale") or "").lower()
        if scale in ("m", "b", "k") and not m.group("cur"):
            scale = ""                         # a bare "5 m" is too ambiguous (metres, minutes)
        v *= SCALE.get(scale, 1)
        pct = bool(m.group("pct"))
        cur = next((code for sym, code in CURRENCY if (m.group("cur") or "").upper() == sym.upper()), None)
        return {"value": v / 100 if pct else v, "currency": cur, "percent": pct}
    return None


def quote_ok(page_text: str, quote: str, value_text: str) -> bool:
    """The quote is verbatim in the page (whitespace and case aside) and holds the number as written."""
    q = norm(quote)
    return bool(q) and q in norm(page_text) and norm(value_text) in q and parse_amount(value_text) is not None


def sourced(name: str, value: float, unit: str, source_url: str, quote: str, **extra) -> dict:
    return {"name": name, "value": value, "unit": unit, "source_url": source_url, "quote": quote,
            "assumption": False, **extra}


def assumed(name: str, value: float, unit: str, rationale: str, **extra) -> dict:
    return {"name": name, "value": value, "unit": unit, "source_url": None, "quote": None,
            "assumption": True, "rationale": rationale, **extra}


def computed(name: str, value: float, unit: str, formula: str, inputs: list[dict]) -> dict:
    return {"name": name, "value": value, "unit": unit, "source_url": None, "quote": None,
            "assumption": any(i.get("assumption") for i in inputs), "formula": formula,
            "inputs": [i["name"] for i in inputs]}


def fmt(v: float | None, unit: str = "") -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "-"
    if unit in ("share", "ratio_pct"):
        return f"{v * 100:.1f}%"
    a = abs(v)
    s = (f"{v / 1e9:.2f} billion" if a >= 1e9 else f"{v / 1e6:.2f} million" if a >= 1e6
         else f"{v:,.0f}" if a >= 100 else f"{v:,.2f}")
    return f"{s} {unit}".strip()
