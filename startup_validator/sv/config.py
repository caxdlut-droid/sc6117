"""Central settings. Every threshold that affects results lives here so it can be
reported in Evaluation.pdf and changed without touching module code."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _temperature() -> float | None:
    raw = os.getenv("SV_TEMPERATURE", "0").strip().lower()
    return None if raw in {"", "none"} else float(raw)


# Every provider below speaks the OpenAI-compatible chat/embeddings API, so one client
# (the `openai` SDK) covers all of them; only base_url, key and model names change.
# Switch with SV_PROVIDER in .env. "structured" picks how JSON output is enforced:
#   parse = OpenAI native structured outputs (chat.completions.parse)
#   json  = JSON mode + schema in the prompt + pydantic validation with retry
PROVIDERS: dict[str, dict] = {
    "openai": {"base_url": None, "key_env": "OPENAI_API_KEY", "structured": "parse",
               "main": "gpt-4o", "mini": "gpt-4o-mini", "embed": "text-embedding-3-small",
               "embed_batch": 100},
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
               "key_env": "GEMINI_API_KEY", "structured": "json",
               "main": "gemini-2.5-flash", "mini": "gemini-2.5-flash-lite",
               "embed": "gemini-embedding-001", "embed_batch": 100},
    "qwen": {"base_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
             "key_env": "DASHSCOPE_API_KEY", "structured": "json",
             "main": "qwen-plus", "mini": "qwen-turbo", "embed": "text-embedding-v3",
             "embed_batch": 10},
    # DeepSeek has no embeddings API, so it defaults to local embeddings (no key needed)
    "deepseek": {"base_url": "https://api.deepseek.com", "key_env": "DEEPSEEK_API_KEY",
                 "structured": "json", "main": "deepseek-chat", "mini": "deepseek-chat",
                 "embed": "", "embed_batch": 100, "embed_provider": "local"},
    "ollama": {"base_url": "http://localhost:11434/v1", "key_env": "", "structured": "json",
               "main": "qwen2.5:7b", "mini": "qwen2.5:7b", "embed": "nomic-embed-text",
               "embed_batch": 32},
    # embeddings only: runs on your machine via fastembed (ONNX, CPU). BGE as in the workflow doc.
    "local": {"base_url": None, "key_env": "", "structured": "json", "main": "", "mini": "",
              "embed": "BAAI/bge-small-en-v1.5", "embed_batch": 64},
}


def _env(name: str, default: str = "") -> str:
    v = os.getenv(name)
    return default if v is None or not v.strip() else v.strip()


def _provider(name: str) -> dict:
    if name not in PROVIDERS:
        raise ValueError(f"Unknown SV_PROVIDER {name!r}; choose one of {sorted(PROVIDERS)}")
    return PROVIDERS[name]


def _key(spec: dict) -> str:
    return _env("SV_API_KEY") or (_env(spec["key_env"]) if spec["key_env"] else "ollama")


@dataclass(frozen=True)
class Settings:
    provider: str = "deepseek"
    api_key: str = ""
    base_url: str | None = None
    structured: str = "json"
    model_main: str = "deepseek-chat"
    model_mini: str = "deepseek-chat"
    model_extract: str = "deepseek-chat"
    embed_provider: str = "local"
    embed_api_key: str = ""
    embed_base_url: str | None = None
    embed_model: str = "BAAI/bge-small-en-v1.5"
    embed_batch: int = 64
    temperature: float | None = 0.0
    db_path: str = "data/sv.db"
    author_salt: str = "change-me"
    workers: int = 6
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "startup-validator/0.1"

    # M2
    fuzzy_quote_threshold: float = 0.95
    fine_distance: float = 0.35     # cosine distance for "same specific pain"
    coarse_distance: float = 0.55   # cosine distance for "same theme"
    # M3
    weights: dict = field(default_factory=lambda: {
        "frequency": 0.30, "emotion": 0.25, "recency": 0.20, "payment": 0.25})
    min_authors: int = 5
    min_platforms: int = 2
    half_life_months: float = 12.0
    freq_cap: int = 30
    top_k_sensitivity: int = 5
    # M4
    fit_candidates: int = 15
    fit_llm_top: int = 8
    # M5
    min_queries: int = 4
    max_web_pages: int = 8
    max_play_apps: int = 4

    # M9
    form_action: str = ""           # e.g. a Formspree endpoint; empty = Netlify Forms

    @property
    def has_key(self) -> bool:
        return bool(self.api_key)

    @property
    def key_hint(self) -> str:
        env = PROVIDERS[self.provider]["key_env"] or "SV_API_KEY"
        return f"{env} (provider: {self.provider})"

    @classmethod
    def from_env(cls) -> "Settings":
        name = _env("SV_PROVIDER", "deepseek").lower()
        spec = _provider(name)
        if name == "local":
            raise ValueError("'local' only provides embeddings; use it as SV_EMBED_PROVIDER")
        ename = _env("SV_EMBED_PROVIDER", spec.get("embed_provider", name)).lower()
        espec = _provider(ename)
        main = _env("SV_MODEL_MAIN", spec["main"])
        return cls(
            provider=name,
            api_key=_key(spec),
            base_url=_env("SV_BASE_URL") or spec["base_url"],
            structured=_env("SV_STRUCTURED", spec["structured"]),
            model_main=main,
            model_mini=_env("SV_MODEL_MINI", spec["mini"]),
            model_extract=_env("SV_MODEL_EXTRACT", main),
            embed_provider=ename,
            embed_api_key=_env("SV_EMBED_API_KEY") or (
                _env(espec["key_env"]) if espec["key_env"] else "ollama"),
            embed_base_url=_env("SV_EMBED_BASE_URL") or espec["base_url"],
            embed_model=_env("SV_EMBED_MODEL", espec["embed"]),
            embed_batch=int(_env("SV_EMBED_BATCH", str(espec["embed_batch"]))),
            form_action=_env("SV_FORM_ACTION"),
            temperature=_temperature(),
            db_path=os.getenv("SV_DB_PATH", "data/sv.db"),
            author_salt=os.getenv("SV_AUTHOR_SALT", "change-me"),
            workers=int(os.getenv("SV_WORKERS", "6")),
            reddit_client_id=os.getenv("REDDIT_CLIENT_ID", ""),
            reddit_client_secret=os.getenv("REDDIT_CLIENT_SECRET", ""),
            reddit_user_agent=os.getenv("REDDIT_USER_AGENT", "startup-validator/0.1"),
        )
