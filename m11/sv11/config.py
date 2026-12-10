"""Central settings for the M11 service. Everything that changes a verdict lives here, so it
can be reported in the evaluation and changed without touching module code."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _s(name: str, default: str) -> str:
    return os.getenv(name, "").strip() or default


def _f(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    return float(raw) if raw else default


def _i(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    return int(raw) if raw else default


@dataclass(frozen=True)
class Settings:
    # ---- model (the configuration evaluated on the development set) ----
    openai_api_key: str = ""
    model: str = "gpt-4.1-mini"
    temperature: float = 0.2
    runs: int = 3                      # verdict = majority of this many independent calls
    prompt_version: str = "m11_v3"     # m11_v3 (frozen, evaluated), m11_v4 or m11_v5 (new decision structure)
    request_timeout: float = 60.0
    api_retries: int = 3               # transient API errors only (connection, timeout, 429, 5xx)

    # ---- converter (M1-M5 report -> M11 case) ----
    max_pains: int = 4
    quotes_per_pain: int = 4
    gaps_per_pain: int = 2

    # ---- web API ----
    db_path: str = "data/m11.db"
    max_report_chars: int = 400_000    # a full M1-M5 report snapshot is about 50-100k characters
    enabled: bool = True

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            openai_api_key=_s("OPENAI_API_KEY", ""),
            model=_s("M11_MODEL", "gpt-4.1-mini"),
            temperature=_f("M11_TEMPERATURE", 0.2),
            runs=_i("M11_RUNS", 3),
            prompt_version=_s("M11_PROMPT", "m11_v3"),
            request_timeout=_f("M11_REQUEST_TIMEOUT", 60.0),
            api_retries=_i("M11_API_RETRIES", 3),
            max_pains=_i("M11_MAX_PAINS", 4),
            quotes_per_pain=_i("M11_QUOTES_PER_PAIN", 4),
            gaps_per_pain=_i("M11_GAPS_PER_PAIN", 2),
            db_path=_s("M11_DB_PATH", "data/m11.db"),
            max_report_chars=_i("M11_MAX_REPORT_CHARS", 400_000),
            enabled=_s("M11_ENABLED", "1").lower() not in {"0", "false", "no", "off"},
        )
