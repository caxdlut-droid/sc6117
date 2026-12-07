"""Accounts for the web app: users, login tokens, quotas and the index of background jobs.

One small SQLite database (accounts.db) next to the workspaces. It holds no evidence and no
reports: each user's work lives in that user's own workspace database (see workspaces.py).
  - users: e-mail + scrypt password hash (salted, stdlib hashlib.scrypt).
  - tokens: login tokens; only their SHA-256 is stored, so a leaked database gives no sessions.
  - jobs: every background task (validation, market sizing) with its owner, so a server restart
    can mark the interrupted ones and validations per day can be counted.
  - events: quota-counted actions (M11 advice requests).
  - public_pages: generated landing pages / pitch decks that are public by link."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

DDL = """
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE, pw_hash TEXT, created_at TEXT,
  disabled INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS tokens(token_hash TEXT PRIMARY KEY, user_id TEXT, created_at TEXT, expires_at TEXT);
CREATE TABLE IF NOT EXISTS jobs(task_id TEXT PRIMARY KEY, user_id TEXT, kind TEXT, status TEXT, created_at TEXT,
  updated_at TEXT);
CREATE INDEX IF NOT EXISTS jobs_user ON jobs(user_id, created_at);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT, kind TEXT, ts TEXT);
CREATE INDEX IF NOT EXISTS events_user ON events(user_id, kind, ts);
CREATE TABLE IF NOT EXISTS public_pages(gen_id TEXT PRIMARY KEY, user_id TEXT);
"""
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$")
LOCAL_USER = {"id": "local", "email": "local", "local": True}
MAX_FAILED, FAILED_WINDOW = 5, 15 * 60          # login attempts per e-mail per 15 minutes


class AccountError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def now() -> datetime:
    return datetime.now(timezone.utc)


def day_start() -> str:
    """Quotas reset at 00:00 UTC."""
    return now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()


def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${dk.hex()}"


def check_password(pw: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, dk = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=len(dk) // 2)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(got.hex(), dk)


def _sha(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class Accounts:
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self._failed: dict[str, list[float]] = {}
        with self.lock:
            if path != ":memory:":
                self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.executescript(DDL)
            self.conn.commit()

    def _x(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        with self.lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur

    def _q(self, sql: str, params: tuple = ()) -> list[dict]:
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    # ---------------- users and login
    def register(self, email: str, password: str) -> dict:
        email = email.strip().lower()
        if not EMAIL.match(email):
            raise AccountError(422, "enter a valid e-mail address")
        if len(password) < 8 or len(password) > 200:
            raise AccountError(422, "the password needs at least 8 characters")
        uid = f"usr_{secrets.token_hex(8)}"
        try:
            self._x("INSERT INTO users(id, email, pw_hash, created_at) VALUES (?,?,?,?)",
                    (uid, email, hash_password(password), now().isoformat()))
        except sqlite3.IntegrityError as e:
            raise AccountError(409, "an account with this e-mail already exists; log in instead") from e
        return {"id": uid, "email": email}

    def login(self, email: str, password: str) -> dict:
        email = email.strip().lower()
        t = time.time()
        recent = [x for x in self._failed.get(email, []) if t - x < FAILED_WINDOW]
        if len(recent) >= MAX_FAILED:
            raise AccountError(429, "too many failed attempts; try again in 15 minutes")
        rows = self._q("SELECT id, email, pw_hash, disabled FROM users WHERE email=?", (email,))
        if not rows or not check_password(password, rows[0]["pw_hash"]):
            self._failed[email] = recent + [t]
            raise AccountError(401, "wrong e-mail or password")
        if rows[0]["disabled"]:
            raise AccountError(403, "this account is disabled")
        self._failed.pop(email, None)
        return {"id": rows[0]["id"], "email": rows[0]["email"]}

    def new_token(self, user_id: str, days: int) -> str:
        token = secrets.token_urlsafe(32)
        self._x("INSERT INTO tokens(token_hash, user_id, created_at, expires_at) VALUES (?,?,?,?)",
                (_sha(token), user_id, now().isoformat(), (now() + timedelta(days=days)).isoformat()))
        return token

    def user_for_token(self, token: str | None) -> dict | None:
        if not token:
            return None
        rows = self._q("SELECT u.id, u.email, u.disabled, t.expires_at FROM tokens t JOIN users u ON u.id = t.user_id "
                       "WHERE t.token_hash=?", (_sha(token),))
        if not rows or rows[0]["disabled"] or rows[0]["expires_at"] < now().isoformat():
            return None
        return {"id": rows[0]["id"], "email": rows[0]["email"]}

    def logout(self, token: str | None) -> None:
        if token:
            self._x("DELETE FROM tokens WHERE token_hash=?", (_sha(token),))

    # ---------------- jobs (background tasks)
    def add_job(self, task_id: str, user_id: str, kind: str) -> None:
        t = now().isoformat()
        self._x("INSERT OR REPLACE INTO jobs(task_id, user_id, kind, status, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                (task_id, user_id, kind, "queued", t, t))

    def set_job(self, task_id: str, status: str) -> None:
        self._x("UPDATE jobs SET status=?, updated_at=? WHERE task_id=?", (status, now().isoformat(), task_id))

    def unfinished_jobs(self) -> list[dict]:
        return self._q("SELECT * FROM jobs WHERE status IN ('queued', 'running')")

    def jobs_today(self, user_id: str, kind: str) -> int:
        return self._q("SELECT COUNT(*) n FROM jobs WHERE user_id=? AND kind=? AND created_at >= ?",
                       (user_id, kind, day_start()))[0]["n"]

    # ---------------- quota events
    def add_event(self, user_id: str, kind: str) -> None:
        self._x("INSERT INTO events(user_id, kind, ts) VALUES (?,?,?)", (user_id, kind, now().isoformat()))

    def events_today(self, user_id: str, kind: str) -> int:
        return self._q("SELECT COUNT(*) n FROM events WHERE user_id=? AND kind=? AND ts >= ?",
                       (user_id, kind, day_start()))[0]["n"]

    # ---------------- public pages (landing page / pitch deck, shared by link)
    def publish(self, gen_id: str, user_id: str) -> None:
        self._x("INSERT OR IGNORE INTO public_pages(gen_id, user_id) VALUES (?,?)", (gen_id, user_id))

    def page_owner(self, gen_id: str) -> str | None:
        rows = self._q("SELECT user_id FROM public_pages WHERE gen_id=?", (gen_id,))
        return rows[0]["user_id"] if rows else None
