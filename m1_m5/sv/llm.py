"""DeepSeek client: JSON mode + schema validation + one structural retry + cache + usage log.

DeepSeek exposes an OpenAI-compatible API (base_url https://api.deepseek.com) with
`response_format={"type": "json_object"}`, but no strict JSON-schema mode. So we:
  1. append the Pydantic JSON Schema to the system prompt,
  2. validate the answer in code,
  3. on a structural failure, send the error back and retry ONCE
     (workflow tool spec: "structure invalid -> retry once or mark for manual review"),
  4. then raise StructureError so the caller can mark the item for manual review.
Every successful answer is cached in SQLite, so re-runs and demos are free and reproducible."""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone

from pydantic import BaseModel, ValidationError

from .config import Settings
from .db import Database
from .textutil import sha256_tag

log = logging.getLogger(__name__)

SCHEMA_SUFFIX = ("\n\nReturn exactly one JSON object that conforms to this JSON Schema "
                 "(no markdown, no extra keys):\n{schema}")


class StructureError(Exception):
    """Model output did not match the schema even after one repair attempt."""


class BudgetExceeded(RuntimeError):
    """The user's daily token budget is used up (checked before every paid call; cache hits are free)."""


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
    def __init__(self, settings: Settings, db: Database, client=None, budget=None):
        """budget: optional callable run before each paid call; raises BudgetExceeded to stop."""
        self.s, self.db, self._client, self.budget = settings, db, client, budget

    @property
    def client(self):
        if self._client is None:
            if not self.s.deepseek_api_key:
                raise RuntimeError("DEEPSEEK_API_KEY is not set (copy .env.example to .env)")
            from openai import OpenAI
            self._client = OpenAI(api_key=self.s.deepseek_api_key, base_url=self.s.deepseek_base_url,
                                  timeout=self.s.request_timeout, max_retries=0)
        return self._client

    # ------------------------------------------------------------------
    def json(self, schema: type[BaseModel], system: str, user: str, *,
             model: str | None = None, purpose: str = "", max_tokens: int | None = None) -> BaseModel:
        model = model or self.s.model_main
        system_full = system + SCHEMA_SUFFIX.format(
            schema=json.dumps(schema.model_json_schema(), ensure_ascii=False))
        key = sha256_tag(json.dumps([model, system_full, user, self.s.temperature]))
        hit = self.db.query("SELECT value FROM llm_cache WHERE key=?", (key,))
        if hit:
            self._usage(model, purpose, 0, 0, cache_hit=True, ok=True)
            return schema.model_validate_json(hit[0]["value"])

        if self.budget:
            self.budget()
        messages = [{"role": "system", "content": system_full},
                    {"role": "user", "content": user}]
        repaired, api_failures = False, 0
        while True:
            try:
                resp = self.client.chat.completions.create(
                    model=model, messages=messages, temperature=self.s.temperature,
                    max_tokens=max_tokens or self.s.max_tokens, response_format={"type": "json_object"})
            except Exception as e:  # noqa: BLE001
                api_failures += 1
                if not _retryable(e) or api_failures >= self.s.api_retries:
                    self._usage(model, purpose, 0, 0, cache_hit=False, ok=False)
                    raise RuntimeError(f"DeepSeek call failed ({purpose}): {e}") from e
                time.sleep(2 ** api_failures)
                continue
            u = getattr(resp, "usage", None)
            content = (resp.choices[0].message.content or "").strip()
            try:
                obj = schema.model_validate_json(content)
            except ValidationError as e:
                self._usage(model, purpose, getattr(u, "prompt_tokens", 0),
                            getattr(u, "completion_tokens", 0), cache_hit=False, ok=False)
                if repaired:
                    raise StructureError(f"{purpose}: output did not match {schema.__name__}: "
                                         f"{e.errors()[:3]}") from e
                repaired = True
                messages += [{"role": "assistant", "content": content or "(empty)"},
                             {"role": "user", "content":
                              f"Your JSON did not match the schema:\n{e}\n"
                              "Return the corrected JSON object only."}]
                continue
            self._usage(model, purpose, getattr(u, "prompt_tokens", 0),
                        getattr(u, "completion_tokens", 0), cache_hit=False, ok=True)
            self.db.execute("INSERT OR REPLACE INTO llm_cache(key, value) VALUES (?, ?)",
                            (key, obj.model_dump_json()))
            return obj

    def tokens_since(self, iso_ts: str) -> int:
        r = self.db.query("SELECT COALESCE(SUM(prompt_tokens + completion_tokens), 0) n FROM llm_usage WHERE ts >= ?",
                          (iso_ts,))
        return int(r[0]["n"])

    def _usage(self, model, purpose, pt, ct, *, cache_hit: bool, ok: bool) -> None:
        self.db.execute(
            "INSERT INTO llm_usage(ts, model, purpose, prompt_tokens, completion_tokens, cache_hit, ok) "
            "VALUES (?,?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), model, purpose, int(pt or 0), int(ct or 0),
             int(cache_hit), int(ok)))
