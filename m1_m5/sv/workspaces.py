"""One workspace per user: that user's own SQLite database (sessions, reports, evidence, clusters,
LLM cache and token usage), the LLM / embedder / store bound to it, and a lock.

Isolation: a validation copies the session's profile and idea into the workspace and runs
extract / cluster / score there, so one user's posts and clusters never change another user's
results. Runs of the same user are serialised by the workspace lock; runs of different users
run in parallel (the task pool in app.py has several workers).

Local mode (Settings.auth False) has a single user "local" whose workspace is Settings.db_path,
the database the command line (run.py) uses, so the CLI and the web app share the same data."""
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from pathlib import Path

from .accounts import day_start
from .config import Settings
from .db import Database
from .embed import Embedder
from .llm import LLM, BudgetExceeded
from .sessions import Store


@dataclass
class Workspace:
    user_id: str
    db: Database
    llm: LLM
    emb: Embedder
    store: Store
    report_path: str
    lock: threading.Lock = field(default_factory=threading.Lock)

    def tokens_today(self) -> int:
        return self.llm.tokens_since(day_start())


def base_dir(s: Settings) -> Path:
    return Path(s.db_path).parent if s.db_path != ":memory:" else Path("data")


def users_dir(s: Settings) -> Path:
    return Path(s.users_dir) if s.users_dir else base_dir(s) / "users"


def accounts_path(s: Settings) -> str:
    if s.accounts_db_path:
        return s.accounts_db_path
    return ":memory:" if s.db_path == ":memory:" else str(base_dir(s) / "accounts.db")


class Workspaces:
    def __init__(self, s: Settings, llm_client=None):
        self.s, self.client = s, llm_client
        self._spaces: dict[str, Workspace] = {}
        self._lock = threading.Lock()

    def get(self, user_id: str) -> Workspace:
        with self._lock:
            ws = self._spaces.get(user_id)
            if ws is None:
                ws = self._spaces[user_id] = self._open(user_id)
            return ws

    def _open(self, user_id: str) -> Workspace:
        if user_id == "local":
            db_path, report = self.s.db_path, "outputs/report.md"
        else:
            if not user_id.replace("_", "").isalnum():          # ids are ours, but never build a path from junk
                raise ValueError("bad user id")
            d = users_dir(self.s) / user_id
            db_path, report = str(d / "sv.db"), str(d / "report.md")
        db = Database(db_path)
        ws = Workspace(user_id, db, None, Embedder(self.s, db), Store(db), report)   # type: ignore[arg-type]
        ws.llm = LLM(self.s, db, self.client, budget=self._budget(ws))
        return ws

    def _budget(self, ws: Workspace):
        limit = self.s.user_daily_tokens

        def check() -> None:
            if limit and ws.llm.tokens_since(day_start()) >= limit:
                raise BudgetExceeded(f"daily token budget of {limit:,} used up for this account; "
                                     "it resets at 00:00 UTC")
        return check
