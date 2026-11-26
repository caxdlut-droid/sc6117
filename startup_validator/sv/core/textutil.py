"""Pure helpers (no pydantic / network) so they can be unit-tested anywhere."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import datetime, timezone
from difflib import SequenceMatcher

_PUNCT = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2026": "...",
})


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).translate(_PUNCT)
    return re.sub(r"\s+", " ", s).strip().casefold()


def verify_quote(source_text: str, quote: str, fuzzy_threshold: float = 0.95) -> tuple[bool, str]:
    """Return (ok, method). Tier 1: normalised substring. Tier 2: the longest
    contiguous matching block must cover >= fuzzy_threshold of the quote.
    Anything else is rejected, never repaired."""
    nq, nt = norm(quote), norm(source_text)
    if not nq:
        return False, "empty"
    if nq in nt:
        return True, "exact"
    nt = nt[:20000]
    m = SequenceMatcher(None, nt, nq, autojunk=False).find_longest_match(0, len(nt), 0, len(nq))
    if m.size / len(nq) >= fuzzy_threshold:
        return True, "fuzzy"
    return False, "failed"


def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def hash_author(name: str | None, salt: str) -> str:
    if not name:
        return ""
    return sha256_hex(f"{salt}|{name}")[:16]


def age_months(date_str: str | None, today: datetime | None = None) -> float | None:
    if not date_str:
        return None
    try:
        d = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    today = today or datetime.now(timezone.utc)
    return max((today - d).total_seconds() / (86400 * 30.4375), 0.0)
