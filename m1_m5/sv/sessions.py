"""Sessions, tasks and versioned records for the web backend (plan sections 2-3).

Data objects (plan): FounderProfile + IdeaVersion live in a session; a validation run
writes a ValidationReport snapshot (immutable, with its idea version); DecisionAdvice
(M11) is stored per report; ConfirmedIdea locks one idea version + one report;
GeneratedAsset (M9 landing / M10 pitch) records both ids and keeps every edited version.

The evidence base (posts, clusters, scores) is shared by all sessions. A validation run
copies the session's profile and idea into the workspace and runs under one global lock,
so runs from different sessions are serialised; each run's report is saved as a
snapshot, so later runs never change an earlier report."""
from __future__ import annotations

import json
import secrets
import threading
from datetime import datetime, timezone

from .db import Database

DDL = """
CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, created_at TEXT, updated_at TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, session_id TEXT, kind TEXT, status TEXT,
  created_at TEXT, updated_at TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY, session_id TEXT, idea_version INTEGER,
  created_at TEXT, data TEXT, markdown TEXT);
CREATE TABLE IF NOT EXISTS advice(report_id TEXT PRIMARY KEY, created_at TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS confirmations(id TEXT PRIMARY KEY, session_id TEXT, idea_version INTEGER,
  report_id TEXT, created_at TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS generations(id TEXT PRIMARY KEY, confirmed_id TEXT, kind TEXT,
  created_at TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS generation_versions(gen_id TEXT, version INTEGER, created_at TEXT,
  source TEXT, content TEXT, PRIMARY KEY(gen_id, version));
CREATE TABLE IF NOT EXISTS signups(id INTEGER PRIMARY KEY AUTOINCREMENT, gen_id TEXT, created_at TEXT,
  email TEXT, would_use INTEGER, reason TEXT);
"""

WORKSPACE_LOCK = threading.Lock()   # one validation at a time touches the shared workspace


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(6)}"


class Store:
    def __init__(self, db: Database):
        self.db = db
        with db.lock:
            db.conn.executescript(DDL)
            db.conn.commit()

    # ---------------- sessions
    def create_session(self, opening: str) -> dict:
        sid = new_id("ses")
        data = {"id": sid, "transcript": [], "pending": [opening], "profile": None,
                "profile_missing": None, "idea_versions": [], "stage": "profile",
                "active_task": None, "confirmed_id": None}
        t = now()
        self.db.execute("INSERT INTO sessions(id, created_at, updated_at, data) VALUES (?,?,?,?)",
                        (sid, t, t, json.dumps(data, ensure_ascii=False)))
        return data

    def get_session(self, sid: str) -> dict | None:
        rows = self.db.query("SELECT data FROM sessions WHERE id=?", (sid,))
        return json.loads(rows[0]["data"]) if rows else None

    def save_session(self, data: dict) -> dict:
        self.db.execute("UPDATE sessions SET data=?, updated_at=? WHERE id=?",
                        (json.dumps(data, ensure_ascii=False), now(), data["id"]))
        return data

    @staticmethod
    def current_idea(session: dict) -> dict | None:
        return session["idea_versions"][-1] if session["idea_versions"] else None

    # ---------------- tasks
    def create_task(self, sid: str, kind: str) -> dict:
        tid = new_id("task")
        data = {"id": tid, "session_id": sid, "kind": kind, "status": "queued", "stages": [],
                "report_id": None, "error": None}
        t = now()
        self.db.execute("INSERT INTO tasks(id, session_id, kind, status, created_at, updated_at, data) "
                        "VALUES (?,?,?,?,?,?,?)", (tid, sid, kind, "queued", t, t, json.dumps(data)))
        return data

    def update_task(self, data: dict) -> dict:
        self.db.execute("UPDATE tasks SET status=?, updated_at=?, data=? WHERE id=?",
                        (data["status"], now(), json.dumps(data, ensure_ascii=False), data["id"]))
        return data

    def get_task(self, tid: str) -> dict | None:
        rows = self.db.query("SELECT data FROM tasks WHERE id=?", (tid,))
        return json.loads(rows[0]["data"]) if rows else None

    # ---------------- reports
    def save_report(self, sid: str, idea_version: int, data: dict, markdown: str) -> str:
        rid = new_id("rep")
        self.db.execute("INSERT INTO reports(id, session_id, idea_version, created_at, data, markdown) "
                        "VALUES (?,?,?,?,?,?)",
                        (rid, sid, idea_version, now(), json.dumps(data, ensure_ascii=False), markdown))
        return rid

    def get_report(self, rid: str) -> dict | None:
        rows = self.db.query("SELECT * FROM reports WHERE id=?", (rid,))
        if not rows:
            return None
        r = rows[0]
        return {"id": r["id"], "session_id": r["session_id"], "idea_version": r["idea_version"],
                "created_at": r["created_at"], "report": json.loads(r["data"]), "markdown": r["markdown"]}

    def list_reports(self, sid: str) -> list[dict]:
        return self.db.query("SELECT id, idea_version, created_at FROM reports WHERE session_id=? "
                             "ORDER BY created_at", (sid,))

    # ---------------- advice
    def get_advice(self, rid: str) -> dict | None:
        rows = self.db.query("SELECT data FROM advice WHERE report_id=?", (rid,))
        return json.loads(rows[0]["data"]) if rows else None

    def save_advice(self, rid: str, data: dict) -> dict:
        self.db.execute("INSERT OR REPLACE INTO advice(report_id, created_at, data) VALUES (?,?,?)",
                        (rid, now(), json.dumps(data, ensure_ascii=False)))
        return data

    # ---------------- confirmations
    def confirm(self, session: dict, report: dict) -> dict:
        cid = new_id("conf")
        idea = next(v for v in session["idea_versions"] if v["version"] == report["idea_version"])
        data = {"id": cid, "session_id": session["id"], "idea_version": report["idea_version"],
                "idea": {k: idea.get(k) for k in ("target_customer", "problem", "solution")},
                "report_id": report["id"], "confirmed_at": now()}
        self.db.execute("INSERT INTO confirmations(id, session_id, idea_version, report_id, created_at, data) "
                        "VALUES (?,?,?,?,?,?)", (cid, session["id"], data["idea_version"], report["id"],
                                                 data["confirmed_at"], json.dumps(data, ensure_ascii=False)))
        return data

    def get_confirmation(self, cid: str) -> dict | None:
        rows = self.db.query("SELECT data FROM confirmations WHERE id=?", (cid,))
        return json.loads(rows[0]["data"]) if rows else None

    # ---------------- generations (versioned)
    def find_generation(self, cid: str, kind: str) -> dict | None:
        rows = self.db.query("SELECT id FROM generations WHERE confirmed_id=? AND kind=?", (cid, kind))
        return self.get_generation(rows[0]["id"]) if rows else None

    def save_generation(self, cid: str, kind: str, content: dict, source: str, gen_id: str | None = None) -> dict:
        if gen_id is None:
            gen_id = new_id("gen")
            self.db.execute("INSERT INTO generations(id, confirmed_id, kind, created_at, data) VALUES (?,?,?,?,?)",
                            (gen_id, cid, kind, now(), "{}"))
        v = self.db.query("SELECT COALESCE(MAX(version), 0) v FROM generation_versions WHERE gen_id=?",
                          (gen_id,))[0]["v"] + 1
        self.db.execute("INSERT INTO generation_versions(gen_id, version, created_at, source, content) "
                        "VALUES (?,?,?,?,?)", (gen_id, v, now(), source, json.dumps(content, ensure_ascii=False)))
        return self.get_generation(gen_id)

    def get_generation(self, gen_id: str, version: int | None = None) -> dict | None:
        g = self.db.query("SELECT * FROM generations WHERE id=?", (gen_id,))
        if not g:
            return None
        sql = "SELECT * FROM generation_versions WHERE gen_id=? " + (
            "AND version=?" if version else "ORDER BY version DESC LIMIT 1")
        rows = self.db.query(sql, (gen_id, version) if version else (gen_id,))
        if not rows:
            return None
        n = self.db.query("SELECT COUNT(*) n FROM generation_versions WHERE gen_id=?", (gen_id,))[0]["n"]
        return {"id": gen_id, "confirmed_id": g[0]["confirmed_id"], "kind": g[0]["kind"],
                "version": rows[0]["version"], "versions": n, "source": rows[0]["source"],
                "created_at": rows[0]["created_at"], "content": json.loads(rows[0]["content"])}

    # ---------------- landing sign-ups
    def add_signup(self, gen_id: str, email: str, would_use: bool, reason: str) -> int:
        cur = self.db.execute("INSERT INTO signups(gen_id, created_at, email, would_use, reason) VALUES (?,?,?,?,?)",
                              (gen_id, now(), email, int(would_use), reason))
        return cur.lastrowid

    def signup_stats(self, gen_id: str) -> dict:
        rows = self.db.query("SELECT would_use, reason, created_at FROM signups WHERE gen_id=? ORDER BY id", (gen_id,))
        return {"signups": len(rows), "would_use": sum(r["would_use"] for r in rows),
                "reasons": [r["reason"] for r in rows if r["reason"]]}
