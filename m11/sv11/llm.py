"""OpenAI client for M11: strict JSON-schema output + cache + usage log.

The call is the one evaluated on the development set: chat completions, gpt-4.1-mini,
temperature 0.2, response_format json_schema (strict). Unlike DeepSeek (M1-M5), OpenAI
enforces the schema itself, so there is no schema-repair retry here; content checks
(evidence ids, pivot fields) and their one retry live in advice.py, as in the evaluation.
Transient API errors are retried with backoff. Every answer is cached in SQLite by
(model, system, user, temperature, run index), so re-requests and demos are free."""
from __future__ import annotations

import hashlib
import json
import logging
import time
from datetime import datetime, timezone

from .config import Settings
from .db import Database

log = logging.getLogger(__name__)


def _retryable(exc: Exception) -> bool:
    try:
        import openai
    except ImportError:  # pragma: no cover
        return True
    if isinstance(exc, (openai.APIConnectionError, openai.APITimeoutError, openai.RateLimitError)):
        return True
    if isinstance(exc, openai.APIStatusError):
        return exc.status_code >= 500
    return False


class LLM:
    def __init__(self, settings: Settings, db: Database, client=None):
        self.s, self.db, self._client = settings, db, client

    @property
    def client(self):
        if self._client is None:
            if not self.s.openai_api_key:
                raise RuntimeError("OPENAI_API_KEY is not set (copy .env.example to .env)")
            from openai import OpenAI
            self._client = OpenAI(api_key=self.s.openai_api_key, timeout=self.s.request_timeout, max_retries=0)
        return self._client

    def call(self, system: str, user: str, schema: dict, *, run: int = 0,
             purpose: str = "m11_advice") -> tuple[dict, dict]:
        """Return (parsed JSON, usage). usage: prompt_tokens, completion_tokens, cache_hit."""
        model = self.s.model
        key = hashlib.sha256(json.dumps([model, system, user, self.s.temperature, run]).encode()).hexdigest()
        hit = self.db.query("SELECT value, usage FROM llm_cache WHERE key=?", (key,))
        if hit:
            self._usage(model, purpose, 0, 0, cache_hit=True, ok=True)
            return json.loads(hit[0]["value"]), {**json.loads(hit[0]["usage"]), "cache_hit": True}

        failures = 0
        while True:
            try:
                resp = self.client.chat.completions.create(
                    model=model, temperature=self.s.temperature,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                    response_format={"type": "json_schema", "json_schema": schema})
                break
            except Exception as e:  # noqa: BLE001
                failures += 1
                if not _retryable(e) or failures >= self.s.api_retries:
                    self._usage(model, purpose, 0, 0, cache_hit=False, ok=False)
                    raise RuntimeError(f"OpenAI call failed ({purpose}): {e}") from e
                time.sleep(2 ** failures)
        u = getattr(resp, "usage", None)
        usage = {"prompt_tokens": int(getattr(u, "prompt_tokens", 0) or 0),
                 "completion_tokens": int(getattr(u, "completion_tokens", 0) or 0)}
        content = (resp.choices[0].message.content or "").strip()
        try:
            out = json.loads(content)
        except json.JSONDecodeError as e:
            self._usage(model, purpose, usage["prompt_tokens"], usage["completion_tokens"], cache_hit=False, ok=False)
            raise RuntimeError(f"OpenAI returned non-JSON content ({purpose})") from e
        self._usage(model, purpose, usage["prompt_tokens"], usage["completion_tokens"], cache_hit=False, ok=True)
        self.db.execute("INSERT OR REPLACE INTO llm_cache(key, value, usage) VALUES (?,?,?)",
                        (key, json.dumps(out, ensure_ascii=False), json.dumps(usage)))
        return out, {**usage, "cache_hit": False}

    def _usage(self, model, purpose, pt, ct, *, cache_hit: bool, ok: bool) -> None:
        self.db.execute(
            "INSERT INTO llm_usage(ts, model, purpose, prompt_tokens, completion_tokens, cache_hit, ok) "
            "VALUES (?,?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), model, purpose, int(pt or 0), int(ct or 0),
             int(cache_hit), int(ok)))
