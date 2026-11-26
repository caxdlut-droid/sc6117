"""Provider-agnostic LLM wrapper.

All supported providers (OpenAI, Gemini, Qwen, DeepSeek, Ollama) expose an
OpenAI-compatible API, so a single `openai` SDK client is used with a different
base_url / key / model per provider (see `config.PROVIDERS`). Modules only ever call
`LLM.parse(schema, system, user)` and `LLM.embed(texts)`; switching to OpenAI later is
`SV_PROVIDER=openai` in .env, nothing else.

Structured output has two strategies:
  * "parse": OpenAI native structured outputs (`chat.completions.parse`).
  * "json":  JSON mode + the JSON Schema in the system prompt; the reply is validated
             with pydantic and, if invalid, sent back once with the error so the model
             can fix it. Works with any provider that returns plain text.
Every result (and every embedding) is cached in sqlite, keyed by provider + model +
prompt, so re-runs and demos are free and reproducible."""
from __future__ import annotations

import json
import logging
import re
import time

import numpy as np
from pydantic import BaseModel, ValidationError

from .config import Settings
from .core.textutil import sha256_hex
from .db import Database

log = logging.getLogger(__name__)


class LLMRefusal(Exception):
    pass


class LocalEmbeddings:
    """Same shape as `client.embeddings` (create(model, input) -> .data[i].embedding), backed
    by fastembed on CPU. The model (~130 MB) downloads once on first use; if Hugging Face is
    blocked on your network, set HF_ENDPOINT=https://hf-mirror.com."""

    def __init__(self):
        self.embeddings = self
        self._models: dict = {}

    def create(self, model: str, input: list[str]):
        from types import SimpleNamespace
        if model not in self._models:
            from fastembed import TextEmbedding
            self._models[model] = TextEmbedding(model)
        vecs = self._models[model].embed(list(input))
        return SimpleNamespace(data=[SimpleNamespace(embedding=v.tolist()) for v in vecs])


_FENCE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.I)


def extract_json(text: str) -> str:
    """Strip markdown fences / chatter around the first JSON object in a reply."""
    t = _FENCE.sub("", (text or "").strip())
    if t.startswith("{"):
        return t
    start, end = t.find("{"), t.rfind("}")
    return t[start:end + 1] if start != -1 and end > start else t


def schema_instruction(schema: type[BaseModel]) -> str:
    return ("\n\nReturn ONLY one JSON object (no markdown, no commentary) that validates "
            "against this JSON Schema. Include every property.\n"
            + json.dumps(schema.model_json_schema(), ensure_ascii=False))


def _client(api_key: str, base_url: str | None):
    from openai import OpenAI
    return OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)


class LLM:
    def __init__(self, settings: Settings, db: Database, client=None, embed_client=None):
        self.s, self.db = settings, db
        self._client, self._embed_client = client, embed_client
        self._json_mode = True   # turned off if a provider rejects response_format

    # ---- clients -------------------------------------------------------------
    @property
    def client(self):
        if self._client is None:
            if not self.s.api_key:
                raise RuntimeError(f"No API key: set {self.s.key_hint} in .env (see .env.example)")
            self._client = _client(self.s.api_key, self.s.base_url)
        return self._client

    @property
    def embed_client(self):
        if self._embed_client is None:
            if self.s.embed_provider == "local":
                self._embed_client = LocalEmbeddings()
            elif self.s.embed_provider == self.s.provider and self.s.embed_base_url == self.s.base_url:
                self._embed_client = self.client
            else:
                if not self.s.embed_api_key:
                    raise RuntimeError("No embedding API key: set SV_EMBED_API_KEY or the "
                                       f"key of provider {self.s.embed_provider!r}")
                self._embed_client = _client(self.s.embed_api_key, self.s.embed_base_url)
        return self._embed_client

    # ---- structured generation ---------------------------------------------------
    def parse(self, schema: type[BaseModel], system: str, user: str, model: str | None = None):
        model = model or self.s.model_main
        key = sha256_hex(json.dumps([self.s.provider, model, system, user, schema.__name__,
                                     self.s.temperature, self.s.structured]))
        hit = self.db.query("SELECT value FROM llm_cache WHERE key=?", (key,))
        if hit:
            return schema.model_validate_json(hit[0]["value"])
        call = self._parse_native if self.s.structured == "parse" else self._parse_json
        last: Exception | None = None
        for attempt in range(5):
            try:
                out = call(schema, system, user, model)
                self.db.execute("INSERT OR REPLACE INTO llm_cache(key, value) VALUES (?, ?)",
                                (key, out.model_dump_json()))
                return out
            except LLMRefusal:
                raise
            except Exception as e:  # rate limits, timeouts, transient API errors, bad JSON
                last = e
                log.warning("LLM call failed (attempt %d): %s", attempt + 1, str(e)[:300])
                time.sleep(min(30, 2 ** (attempt + 1)))  # free tiers rate-limit hard
        raise RuntimeError(f"LLM call failed after retries: {last}")

    def _kwargs(self) -> dict:
        return {} if self.s.temperature is None else {"temperature": self.s.temperature}

    def _parse_native(self, schema, system, user, model):
        comp = self.client.chat.completions.parse(
            model=model, messages=[{"role": "system", "content": system},
                                   {"role": "user", "content": user}],
            response_format=schema, **self._kwargs())
        msg = comp.choices[0].message
        if msg.parsed is None:
            raise LLMRefusal(msg.refusal or "empty parse")
        return msg.parsed

    def _chat(self, messages: list[dict], model: str) -> str:
        kwargs = self._kwargs()
        if self._json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        try:
            comp = self.client.chat.completions.create(model=model, messages=messages, **kwargs)
        except Exception as e:
            if self._json_mode and "response_format" in str(e):
                log.info("provider rejected JSON mode; falling back to prompt-only JSON")
                self._json_mode = False
                return self._chat(messages, model)
            raise
        return comp.choices[0].message.content or ""

    def _parse_json(self, schema, system, user, model):
        messages = [{"role": "system", "content": system + schema_instruction(schema)},
                    {"role": "user", "content": user}]
        text = self._chat(messages, model)
        try:
            return schema.model_validate_json(extract_json(text))
        except ValidationError as e:
            # one repair round with the validation error, then let the caller retry
            messages += [{"role": "assistant", "content": text},
                         {"role": "user", "content": "That JSON did not match the schema:\n"
                          f"{str(e)[:1500]}\nReturn the corrected JSON object only."}]
            return schema.model_validate_json(extract_json(self._chat(messages, model)))

    # ---- embeddings ----------------------------------------------------------
    def embed(self, texts: list[str], batch: int | None = None) -> np.ndarray:
        if not self.s.embed_model:
            raise RuntimeError(f"Provider {self.s.embed_provider!r} has no embedding model; "
                               "set SV_EMBED_PROVIDER (e.g. gemini) or SV_EMBED_MODEL")
        batch = batch or self.s.embed_batch
        texts = [(t or " ")[:8000] for t in texts]
        keys = [sha256_hex(f"{self.s.embed_provider}|{self.s.embed_model}|{t}") for t in texts]
        vecs: dict[str, np.ndarray] = {}
        for k in set(keys):
            row = self.db.query("SELECT vec FROM embed_cache WHERE key=?", (k,))
            if row:
                vecs[k] = np.frombuffer(row[0]["vec"], dtype=np.float32)
        todo = [(k, t) for k, t in dict(zip(keys, texts)).items() if k not in vecs]
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            resp = self._embed_call([t for _, t in chunk])
            for (k, _), d in zip(chunk, resp.data):
                v = np.asarray(d.embedding, dtype=np.float32)
                vecs[k] = v
                self.db.execute("INSERT OR REPLACE INTO embed_cache(key, vec) VALUES (?, ?)",
                                (k, v.tobytes()))
        mat = np.vstack([vecs[k] for k in keys])
        return mat / np.clip(np.linalg.norm(mat, axis=1, keepdims=True), 1e-12, None)

    def _embed_call(self, inputs: list[str]):
        last: Exception | None = None
        for attempt in range(4):
            try:
                return self.embed_client.embeddings.create(model=self.s.embed_model, input=inputs)
            except Exception as e:
                last = e
                time.sleep(2 ** attempt)
        raise RuntimeError(f"embedding call failed after retries: {last}")
