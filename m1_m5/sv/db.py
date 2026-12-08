"""SQLite storage. Everything (raw posts, LLM outputs, embeddings, page snapshots) is
kept, so every number in the report can be traced and re-runs cost nothing."""
from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

DDL = """
CREATE TABLE IF NOT EXISTS raw_posts(
  item_id TEXT PRIMARY KEY, platform TEXT, source_url TEXT, post_text TEXT,
  post_text_hash TEXT, post_date TEXT, author_id_hash TEXT, rating INTEGER,
  query TEXT, fetched_at TEXT);
CREATE TABLE IF NOT EXISTS pain_items(
  item_id TEXT PRIMARY KEY, status TEXT, is_pain_point INTEGER, quote_verified INTEGER,
  record TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS clusters(
  cluster_id TEXT PRIMARY KEY, canonical_pain TEXT, member_ids TEXT, outlier_ids TEXT,
  reason TEXT, method TEXT);
CREATE TABLE IF NOT EXISTS annotations(item_id TEXT PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS scores(cluster_id TEXT PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS profile(id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT, embedding BLOB);
CREATE TABLE IF NOT EXISTS ideas(version INTEGER PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS collect_log(id INTEGER PRIMARY KEY AUTOINCREMENT, run_at TEXT, source TEXT,
  target TEXT, n_posts INTEGER, error TEXT);
CREATE TABLE IF NOT EXISTS fit_results(cluster_id TEXT PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS competitors(id INTEGER PRIMARY KEY AUTOINCREMENT, cluster_id TEXT,
  source_url TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS scans(cluster_id TEXT PRIMARY KEY, data TEXT);
CREATE TABLE IF NOT EXISTS snapshots(url TEXT PRIMARY KEY, text TEXT, fetched_at TEXT);
CREATE TABLE IF NOT EXISTS merge_log(id INTEGER PRIMARY KEY AUTOINCREMENT, run_at TEXT, round INTEGER, a TEXT, b TEXT,
  a_size INTEGER, b_size INTEGER, centroid_similarity REAL, is_same_problem INTEGER,
  merged_canonical_pain TEXT, reason TEXT, confidence REAL, note TEXT);
CREATE TABLE IF NOT EXISTS llm_cache(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS embed_cache(key TEXT PRIMARY KEY, vec BLOB);
CREATE TABLE IF NOT EXISTS llm_usage(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, model TEXT,
  purpose TEXT, prompt_tokens INTEGER, completion_tokens INTEGER, cache_hit INTEGER, ok INTEGER);
"""


class Database:
    """Thin thread-safe sqlite wrapper (LLM calls run in worker threads)."""

    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            if path != ":memory:":      # several worker threads and requests: readers do not block the writer
                self.conn.execute("PRAGMA journal_mode=WAL")
                self.conn.execute("PRAGMA busy_timeout=5000")
            self.conn.executescript(DDL)
            self._migrate()
            self.conn.commit()

    def _migrate(self) -> None:
        """Add columns introduced after a database was first created."""
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(merge_log)")}
        if "round" not in cols:
            self.conn.execute("ALTER TABLE merge_log ADD COLUMN round INTEGER")

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        with self.lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    def put_json(self, table: str, key_col: str, key, data: dict) -> None:
        self.execute(f"INSERT OR REPLACE INTO {table}({key_col}, data) VALUES (?, ?)",
                     (key, json.dumps(data, ensure_ascii=False)))

    def get_json(self, table: str, key_col: str, key) -> dict | None:
        rows = self.query(f"SELECT data FROM {table} WHERE {key_col}=?", (key,))
        return json.loads(rows[0]["data"]) if rows else None

    def all_json(self, table: str) -> list[dict]:
        return [json.loads(r["data"]) for r in self.query(f"SELECT data FROM {table}")]
