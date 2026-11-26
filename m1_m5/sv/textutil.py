"""Pure helpers (no network, no LLM) so they can be unit-tested anywhere."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import datetime, timezone


def norm(s: str) -> str:
    """Workflow 4.1: NFKC, collapse whitespace, lower-case."""
    s = unicodedata.normalize("NFKC", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_ok(post_text: str, quote: str) -> bool:
    """Workflow 4.1 hard rule: the quote must be a substring of the original post
    after normalisation; otherwise the item is dropped. (A whitespace-only quote is
    rejected too, since its normalised form would match anything.)"""
    nq = norm(quote or "")
    return len(nq) > 0 and nq in norm(post_text or "")


def sha256_tag(s: str) -> str:
    """'sha256:<hex>' as in the stored record format of the workflow."""
    return "sha256:" + hashlib.sha256(s.encode("utf-8")).hexdigest()


def hash_author(name: str | None, salt: str) -> str:
    """Pseudonymous author id: lets M3 count independent authors without storing names."""
    if not name:
        return ""
    return sha256_tag(f"{salt}|{name}")[:23]   # 'sha256:' + 16 hex chars


def parse_date(value) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        d = value
    elif isinstance(value, (int, float)):
        ts = value / 1000 if value > 1e11 else value   # milliseconds or seconds
        d = datetime.fromtimestamp(ts, tz=timezone.utc)
    else:
        try:
            d = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def iso_date(value) -> str | None:
    d = parse_date(value)
    return d.isoformat() if d else None


def age_months(date_str: str | None, today: datetime | None = None) -> float | None:
    d = parse_date(date_str)
    if d is None:
        return None
    today = today or datetime.now(timezone.utc)
    return max((today - d).total_seconds() / (86400 * 30.4375), 0.0)
