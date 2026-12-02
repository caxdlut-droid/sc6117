"""SQLite storage: LLM cache, token usage and saved advice. Every advice keeps its converted
input and per-run outputs, so a verdict can be traced and re-requests cost nothing."""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

DDL = """
CREATE TABLE IF NOT EXISTS llm_cache(key TEXT PRIMARY KEY, value TEXT, usage TEXT);
CREATE TABLE IF NOT EXISTS llm_usage(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, model TEXT,
  purpose TEXT, prompt_tokens INTEGER, completion_tokens INTEGER, cache_hit INTEGER, ok INTEGER);
CREATE TABLE IF NOT EXISTS advice(advice_id TEXT PRIMARY KEY, report_id TEXT, created_at TEXT, data TEXT);
"""


class Database:
    """Thin thread-safe sqlite wrapper."""

    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            self.conn.executescript(DDL)
            self.conn.commit()

    def execute(self, sql: str, params: tuple = ()) -> None:
        with self.lock:
            self.conn.execute(sql, params)
            self.conn.commit()

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self.lock:
            return self.conn.execute(sql, params).fetchall()

    def get_advice(self, advice_id: str) -> dict | None:
        rows = self.query("SELECT data FROM advice WHERE advice_id=?", (advice_id,))
        return json.loads(rows[0]["data"]) if rows else None

    def save_advice(self, advice: dict) -> dict:
        self.execute("INSERT OR REPLACE INTO advice(advice_id, report_id, created_at, data) VALUES (?,?,?,?)",
                     (advice["advice_id"], advice.get("report_id"), advice["meta"]["created_at"],
                      json.dumps(advice, ensure_ascii=False)))
        return advice
