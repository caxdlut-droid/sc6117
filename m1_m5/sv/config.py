"""Central settings. Every threshold that changes results lives here so it can be
reported in Evaluation.pdf and changed without touching module code."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

from .scoring import DEFAULT_WEIGHTS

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
    # ---- DeepSeek (OpenAI-compatible) ----
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    model_main: str = "deepseek-chat"      # extraction, clustering labels, annotation, fit, M5
    model_mini: str = "deepseek-chat"      # M2 screening ("small model" step of the workflow)
    temperature: float = 0.0
    max_tokens: int = 2048
    request_timeout: float = 120.0
    api_retries: int = 4
    workers: int = 8

    # ---- Embeddings (local; DeepSeek has no embedding endpoint) ----
    embed_backend: str = "fastembed"       # fastembed | tfidf
    embed_model: str = "BAAI/bge-small-en-v1.5"

    # ---- Storage / privacy ----
    db_path: str = "data/sv.db"
    author_salt: str = "change-me"

    # ---- Optional source credentials ----
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "startup-validator/0.1"
    # Without a Reddit key, Reddit posts and comments come from the public Arctic Shift archive
    # (no key). Off in code defaults (offline tests), on from the environment unless SV_REDDIT_ARCHIVE=0.
    reddit_archive: bool = False
    reddit_archive_url: str = "https://arctic-shift.photon-reddit.com"
    reddit_archive_years: int = 3          # only posts and comments from the last N years
    reddit_archive_budget: float = 180.0   # seconds of archive searches per collection round
    producthunt_token: str = ""
    tavily_api_key: str = ""               # optional web search (free tier); DuckDuckGo without it
    stackexchange_key: str = ""            # optional; raises the Stack Exchange daily quota

    # ---- M1 ----
    max_followup_rounds: int = 3           # workflow: follow up 2-3 rounds
    max_questions_per_round: int = 3

    idea_match_min: float = 0.6            # cosine similarity for "this cluster is the idea's problem"

    # ---- M2 ----
    cluster_method: str = "agglomerative"  # agglomerative (hierarchical) | hdbscan
    min_cluster_size: int = 2              # hdbscan only
    agglo_distance: float = 0.25           # cosine distance threshold, average linkage
    label_sample: int = 40                 # max items shown to the LLM when naming a cluster
    merge_knn_k: int = 3                   # compare each cluster with its 3 nearest by centroid (0 = off) ...
    merge_knn_min_size: int = 2            # ... among clusters with >= 2 members
    merge_max_pairs: int = 400
    merge_rounds: int = 3                  # recompute neighbours after each round; stop when nothing merges

    # ---- M3 ----
    weights: dict = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    min_authors: int = 5
    min_platforms: int = 2
    half_life_months: float = 12.0
    freq_cap: int = 100                    # workflow default 30 saturates at 30 authors
    stale_months: float = 24.0
    sensitivity_delta: float = 0.1         # workflow: each weight +/- 0.1
    top_k: int = 5

    # ---- M4 ----
    fit_evidence_top: int = 12             # M3 top-12 by evidence all go to the LLM rubric
                                           # (embedding similarity is recorded, never filters);
                                           # 0 = use the embedding pre-filter below instead
    fit_top_n: int = 15                    # pre-filter mode: take M3 top-N ...
    fit_llm_top: int = 8                   # ... and keep this many most similar to the profile
    fit_output: int = 5                    # output top 3-5

    # ---- M5 ----
    min_queries: int = 4
    max_web_pages: int = 8
    max_store_apps: int = 4
    fetch_delay: float = 1.0               # seconds between page requests

    # ---- Web API (plan section 3: limit input size and retries) ----
    max_input_chars: int = 4000
    max_messages_per_session: int = 40
    max_validations_per_session: int = 10
    max_generations_per_asset: int = 5

    # ---- Auto-collect on validate (web app): fetch evidence when the database does not cover the idea ----
    auto_collect: bool = True
    autocollect_min_posts: int = 150       # posts found for the idea; fewer after the last round -> "insufficient"
    autocollect_max_rounds: int = 2        # round 2 expands the search terms
    autocollect_apps_per_store: int = 3    # apps per store per round
    autocollect_hn_per_query: int = 30
    autocollect_reviews_per_star: int = 40 # Google Play, 1-3 stars
    autocollect_apple_pages: int = 2       # App Store RSS pages of 50
    autocollect_reddit_per_query: int = 25 # per subreddit and query (needs REDDIT_CLIENT_ID / SECRET)
    autocollect_se_per_query: int = 30     # Stack Exchange questions per site and query
    autocollect_web_results: int = 6       # web search results per query
    autocollect_web_pages: int = 10        # pages read per round
    autocollect_web_delay: float = 1.0     # seconds between page fetches (politeness)
    autocollect_reuse_hours: float = 24.0  # same search within this many hours -> reuse the saved posts (0 = off)
    # ---- Accounts, isolation and cost limits (web app) ----
    # auth=False: one local user whose workspace is db_path (CLI, tests, a single founder on a laptop).
    # auth=True: sign-up / login; every user has a separate workspace database under users_dir, so
    # one user's evidence, clusters and reports never affect another's. from_env turns it ON by default.
    auth: bool = False
    accounts_db_path: str = ""             # "" -> <db_path folder>/accounts.db
    users_dir: str = ""                    # "" -> <db_path folder>/users
    signup_code: str = ""                  # if set, sign-up needs this invite code
    secure_cookies: bool = False           # set True behind HTTPS
    token_days: int = 30
    task_workers: int = 2                  # validations of different users run in parallel
    user_daily_tokens: int = 3_000_000     # DeepSeek prompt + completion tokens per user per day (0 = no limit)
    user_daily_validations: int = 10       # validation runs per user per day (0 = no limit)
    user_daily_advice: int = 20            # M11 advice requests per user per day (0 = no limit)
    # ---- Probe (agent step): after the first analysis the LLM asks what is still unknown ----
    probe: bool = True                     # with auto-collect: ask, fetch for each question, re-analyse, answer
    probe_max_questions: int = 2

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            deepseek_api_key=_s("DEEPSEEK_API_KEY", ""),
            deepseek_base_url=_s("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            model_main=_s("SV_MODEL_MAIN", "deepseek-chat"),
            model_mini=_s("SV_MODEL_MINI", "deepseek-chat"),
            temperature=_f("SV_TEMPERATURE", 0.0),
            max_tokens=_i("SV_MAX_TOKENS", 2048),
            workers=_i("SV_WORKERS", 8),
            embed_backend=_s("SV_EMBED_BACKEND", "fastembed"),
            embed_model=_s("SV_EMBED_MODEL", "BAAI/bge-small-en-v1.5"),
            db_path=_s("SV_DB_PATH", "data/sv.db"),
            author_salt=_s("SV_AUTHOR_SALT", "change-me"),
            reddit_client_id=_s("REDDIT_CLIENT_ID", ""),
            reddit_client_secret=_s("REDDIT_CLIENT_SECRET", ""),
            reddit_user_agent=_s("REDDIT_USER_AGENT", "startup-validator/0.1"),
            reddit_archive=_s("SV_REDDIT_ARCHIVE", "1") not in ("0", "false", "no"),
            reddit_archive_url=_s("SV_REDDIT_ARCHIVE_URL", "https://arctic-shift.photon-reddit.com"),
            producthunt_token=_s("PRODUCTHUNT_TOKEN", ""),
            tavily_api_key=_s("TAVILY_API_KEY", ""),
            stackexchange_key=_s("STACKEXCHANGE_KEY", ""),
            cluster_method=_s("SV_CLUSTER_METHOD", "agglomerative"),
            agglo_distance=_f("SV_AGGLO_DISTANCE", 0.25),
            freq_cap=_i("SV_FREQ_CAP", 100),
            idea_match_min=_f("SV_IDEA_MATCH_MIN", 0.6),
            auto_collect=_s("SV_AUTO_COLLECT", "1") not in ("0", "false", "no"),
            autocollect_min_posts=_i("SV_AUTOCOLLECT_MIN_POSTS", 150),
            autocollect_max_rounds=_i("SV_AUTOCOLLECT_MAX_ROUNDS", 2),
            autocollect_web_pages=_i("SV_AUTOCOLLECT_WEB_PAGES", 10),
            autocollect_reuse_hours=_f("SV_AUTOCOLLECT_REUSE_HOURS", 24.0),
            probe=_s("SV_PROBE", "1") not in ("0", "false", "no"),
            probe_max_questions=_i("SV_PROBE_MAX_QUESTIONS", 2),
            auth=_s("SV_AUTH", "1") not in ("0", "false", "no"),
            accounts_db_path=_s("SV_ACCOUNTS_DB_PATH", ""),
            users_dir=_s("SV_USERS_DIR", ""),
            signup_code=_s("SV_SIGNUP_CODE", ""),
            secure_cookies=_s("SV_SECURE_COOKIES", "0") not in ("0", "false", "no"),
            token_days=_i("SV_TOKEN_DAYS", 30),
            task_workers=_i("SV_TASK_WORKERS", 2),
            user_daily_tokens=_i("SV_USER_DAILY_TOKENS", 3_000_000),
            user_daily_validations=_i("SV_USER_DAILY_VALIDATIONS", 10),
            user_daily_advice=_i("SV_USER_DAILY_ADVICE", 20),
        )
