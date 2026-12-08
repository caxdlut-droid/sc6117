"""Accounts, isolation and limits (SV_AUTH=1), offline: sign-up and login, every user's work in a
separate workspace database, other users' sessions / reports / tasks invisible, landing pages
public by link, daily limits, and tasks interrupted by a restart marked as such."""
import os
import tempfile
import time
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
from sv import m5_competitors as m5
from sv.accounts import Accounts, check_password, hash_password
from sv.config import Settings
from sv.m2_collect import save_posts
from sv11.config import Settings as M11Settings
from tests.test_api import FakeDeepSeekApi, FakeOpenAI
from tests.test_pipeline import fake_web, posts

PROFILE = ("I like personal finance and know Python.",
           "About 12 hours per week, S$800 budget, I live in NTU hall.",
           "Flatmates sharing a flat; a web app that splits shared bills.",
           "We keep arguing about who owes what every month.")


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.s = Settings(probe=False, auth=True, db_path=str(Path(self.tmp.name) / "sv.db"), embed_backend="tfidf",
                          workers=2, cluster_method="agglomerative", agglo_distance=0.6, max_web_pages=2)
        self._orig = {k: getattr(m5, k) for k in ("web_search", "fetch_page", "store_search", "store_low_reviews")}
        patch = {}
        fake_web(patch)
        for k, v in patch.items():
            setattr(m5, k, v)
        self.app = self.make_app()

    def make_app(self, **changes):
        self.s = replace(self.s, **changes)
        m11_s = M11Settings(db_path=str(Path(self.tmp.name) / "m11.db"))
        return create_app(self.s, FakeDeepSeekApi(), m11_settings=m11_s, m11_client=FakeOpenAI())

    def tearDown(self):
        for k, v in self._orig.items():
            setattr(m5, k, v)
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def user(self, email, app=None):
        c = TestClient(app or self.app)
        r = c.post("/api/auth/register", json={"email": email, "password": "correct horse"})
        self.assertEqual(r.status_code, 201, r.text)
        c.uid = r.json()["user"]["id"]
        save_posts((app or self.app).state.spaces.get(c.uid).db, posts())       # this user's evidence
        return c

    def ready(self, c):
        sid = c.post("/api/sessions").json()["session_id"]
        for t in PROFILE:
            self.assertEqual(c.post(f"/api/sessions/{sid}/messages", json={"text": t}).status_code, 200)
        return sid

    def validate(self, c, sid, status=202):
        r = c.post(f"/api/sessions/{sid}/validate", json={"auto_collect": False})
        self.assertEqual(r.status_code, status, r.text)
        if status != 202:
            return r
        tid = r.json()["task"]["id"]
        for _ in range(600):
            task = c.get(f"/api/tasks/{tid}").json()
            if task["status"] in ("done", "failed"):
                return task
            time.sleep(0.05)
        self.fail("task did not finish")

    # ------------------------------------------------------------------ login
    def test_passwords_are_salted_hashes(self):
        h = hash_password("correct horse")
        self.assertNotIn("correct horse", h)
        self.assertNotEqual(h, hash_password("correct horse"))
        self.assertTrue(check_password("correct horse", h))
        self.assertFalse(check_password("wrong horse", h))

    def test_register_login_logout(self):
        anon = TestClient(self.app)
        self.assertEqual(anon.post("/api/sessions").status_code, 401)
        self.assertEqual(anon.get("/api/me").status_code, 401)
        self.assertTrue(anon.get("/api/auth/config").json()["auth"])
        self.assertEqual(anon.get("/api/health").status_code, 200)
        self.assertEqual(anon.post("/api/auth/register", json={"email": "bad", "password": "correct horse"}).status_code, 422)
        self.assertEqual(anon.post("/api/auth/register", json={"email": "a@x.io", "password": "short"}).status_code, 422)

        a = self.user("A@x.io")
        self.assertEqual(a.get("/api/me").json()["user"]["email"], "a@x.io")
        self.assertEqual(TestClient(self.app).post("/api/auth/register",
                                                    json={"email": "a@x.io", "password": "correct horse"}).status_code, 409)
        c = TestClient(self.app)
        self.assertEqual(c.post("/api/auth/login", json={"email": "a@x.io", "password": "nope"}).status_code, 401)
        token = c.post("/api/auth/login", json={"email": "a@x.io", "password": "correct horse"}).json()["token"]
        self.assertEqual(TestClient(self.app).get("/api/me", headers={"Authorization": f"Bearer {token}"}).status_code, 200)
        cookie = c.cookies.get("sv_token")
        c.post("/api/auth/logout")
        self.assertEqual(TestClient(self.app, cookies={"sv_token": cookie}).get("/api/me").status_code, 401)

        tok = Accounts(str(Path(self.tmp.name) / "accounts.db"))._q("SELECT token_hash FROM tokens")
        self.assertTrue(tok and all(len(t["token_hash"]) == 64 for t in tok))        # only hashes are stored

    def test_repeated_wrong_passwords_are_throttled(self):
        self.user("b@x.io")
        c = TestClient(self.app)
        codes = [c.post("/api/auth/login", json={"email": "b@x.io", "password": "nope"}).status_code for _ in range(6)]
        self.assertEqual(codes, [401] * 5 + [429])
        self.assertEqual(c.post("/api/auth/login", json={"email": "b@x.io", "password": "correct horse"}).status_code, 429)

    def test_invite_code(self):
        app = self.make_app(signup_code="sc6117")
        c = TestClient(app)
        self.assertEqual(c.post("/api/auth/register", json={"email": "c@x.io", "password": "correct horse"}).status_code, 403)
        self.assertEqual(c.post("/api/auth/register", json={"email": "c@x.io", "password": "correct horse",
                                                            "code": "sc6117"}).status_code, 201)

    # ------------------------------------------------------------------ isolation
    def test_users_cannot_see_each_other_and_have_separate_databases(self):
        a, b = self.user("a@x.io"), self.user("b@x.io")
        sid = self.ready(a)
        task = self.validate(a, sid)
        self.assertEqual(task["status"], "done", task)
        rid = task["report_id"]
        for path in (f"/api/sessions/{sid}", f"/api/reports/{rid}", f"/api/reports/{rid}/export", f"/api/tasks/{task['id']}"):
            self.assertEqual(a.get(path).status_code, 200, path)
            self.assertEqual(b.get(path).status_code, 404, path)
        self.assertEqual(b.post(f"/api/sessions/{sid}/messages", json={"text": "hi"}).status_code, 404)
        self.assertEqual(b.post(f"/api/sessions/{sid}/confirm", json={"report_id": rid}).status_code, 404)
        self.assertEqual(b.post(f"/api/reports/{rid}/business-model").status_code, 404)
        self.assertEqual([x["id"] for x in a.get("/api/sessions").json()], [sid])
        self.assertEqual(b.get("/api/sessions").json(), [])

        users = Path(self.tmp.name) / "users"
        self.assertTrue((users / a.uid / "sv.db").exists() and (users / b.uid / "sv.db").exists())
        sa, sb = self.app.state.spaces.get(a.uid), self.app.state.spaces.get(b.uid)
        self.assertGreater(len(sa.db.query("SELECT * FROM clusters")), 0)
        self.assertEqual(sb.db.query("SELECT * FROM clusters"), [])              # A's run did not touch B
        self.assertTrue((users / a.uid / "report.md").exists())

    def test_two_users_validate_at_the_same_time(self):
        a, b = self.user("a@x.io"), self.user("b@x.io")
        sa, sb = self.ready(a), self.ready(b)
        ta = a.post(f"/api/sessions/{sa}/validate", json={"auto_collect": False}).json()["task"]["id"]
        tb = b.post(f"/api/sessions/{sb}/validate", json={"auto_collect": False}).json()["task"]["id"]
        for c, tid in ((a, ta), (b, tb)):
            for _ in range(600):
                t = c.get(f"/api/tasks/{tid}").json()
                if t["status"] in ("done", "failed"):
                    break
                time.sleep(0.05)
            self.assertEqual(t["status"], "done", t)
        self.assertNotEqual(a.get(f"/api/tasks/{ta}").json()["report_id"], b.get(f"/api/tasks/{tb}").json()["report_id"])

    def test_landing_page_is_public_but_its_numbers_are_private(self):
        a, b = self.user("a@x.io"), self.user("b@x.io")
        sid = self.ready(a)
        rid = self.validate(a, sid)["report_id"]
        cid = a.post(f"/api/sessions/{sid}/confirm", json={"report_id": rid}).json()["id"]
        land = a.post("/api/generations", json={"confirmed_id": cid, "kind": "landing"}).json()
        anon = TestClient(self.app)
        self.assertEqual(anon.get(f"/api/generations/{land['id']}/html").status_code, 200)
        self.assertEqual(anon.post(f"/api/generations/{land['id']}/signups",
                                   json={"email": "v@y.io", "would_use": True}).status_code, 201)
        self.assertEqual(a.get(f"/api/generations/{land['id']}/signups").json()["signups"], 1)
        self.assertEqual(b.get(f"/api/generations/{land['id']}/signups").status_code, 404)
        self.assertEqual(anon.get(f"/api/generations/{land['id']}/signups").status_code, 401)
        self.assertEqual(b.get(f"/api/generations/{land['id']}").status_code, 404)
        self.assertEqual(anon.get("/api/generations/gen_nope/html").status_code, 404)

    # ------------------------------------------------------------------ limits
    def test_daily_validation_limit(self):
        self.app = self.make_app(user_daily_validations=1)
        a = self.user("a@x.io")
        sid = self.ready(a)
        self.assertEqual(self.validate(a, sid)["status"], "done")
        r = self.validate(a, sid, status=429)
        self.assertIn("daily limit", r.json()["detail"])
        self.assertEqual(a.get("/api/me").json()["today"]["validations"], 1)

    def test_daily_token_budget(self):
        self.app = self.make_app(user_daily_tokens=1000)
        a = self.user("a@x.io")
        sid = a.post("/api/sessions").json()["session_id"]
        ws = self.app.state.spaces.get(a.uid)
        ws.db.execute("INSERT INTO llm_usage(ts, model, purpose, prompt_tokens, completion_tokens, cache_hit, ok) "
                      "VALUES (?, 'm', 'x', 900, 200, 0, 1)", (datetime.now(timezone.utc).isoformat(),))
        r = a.post(f"/api/sessions/{sid}/messages", json={"text": "I like personal finance."})
        self.assertEqual(r.status_code, 429, r.text)
        self.assertIn("token budget", r.json()["detail"])
        self.assertEqual(a.get("/api/me").json()["today"]["tokens"], 1100)
        b = self.user("b@x.io")                                           # other users are not affected
        sb = b.post("/api/sessions").json()["session_id"]
        self.assertEqual(b.post(f"/api/sessions/{sb}/messages", json={"text": "I like personal finance."}).status_code, 200)

    def test_daily_m11_limit(self):
        self.app = self.make_app(user_daily_advice=1)
        a = self.user("a@x.io")
        sid = self.ready(a)
        rep = a.get(f"/api/reports/{self.validate(a, sid)['report_id']}").json()
        self.assertEqual(TestClient(self.app).post("/api/m11/advice", json={"report": rep}).status_code, 401)
        self.assertEqual(a.post("/api/m11/advice", json={"report": rep, "report_id": rep["id"]}).status_code, 200)
        self.assertEqual(a.post("/api/m11/advice", json={"report": rep, "report_id": rep["id"]}).status_code, 429)
        self.assertEqual(a.get("/api/m11/health").status_code, 200)

    # ------------------------------------------------------------------ restart
    def test_restart_marks_interrupted_tasks(self):
        a = self.user("a@x.io")
        sid = self.ready(a)
        ws = self.app.state.spaces.get(a.uid)
        task = ws.store.create_task(sid, "validate")
        task["status"] = "running"
        ws.store.update_task(task)
        ses = ws.store.get_session(sid)
        ses["active_task"] = task["id"]
        ws.store.save_session(ses)
        self.app.state.accounts.add_job(task["id"], a.uid, "validate")

        app2 = self.make_app()                                            # the server restarts
        self.assertEqual(app2.state.recovered, 1)
        c = TestClient(app2, cookies=dict(a.cookies))
        t = c.get(f"/api/tasks/{task['id']}").json()
        self.assertEqual(t["status"], "failed")
        self.assertIn("server restart", t["error"])
        self.assertIsNone(c.get(f"/api/sessions/{sid}").json()["active_task"])
        self.assertEqual(self.validate(c, sid)["status"], "done")          # can run again


class LocalModeTest(unittest.TestCase):
    def test_local_mode_has_no_login(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Settings(db_path=str(Path(tmp) / "sv.db"), embed_backend="tfidf")
            c = TestClient(create_app(s, FakeDeepSeekApi(), m11_settings=M11Settings(db_path=str(Path(tmp) / "m11.db"))))
            self.assertEqual(c.get("/api/me").json()["user"]["id"], "local")
            self.assertEqual(c.post("/api/sessions").status_code, 201)
            self.assertEqual(c.post("/api/auth/login", json={"email": "a@x.io", "password": "x"}).status_code, 400)
            self.assertTrue(Path(tmp, "sv.db").exists())                   # the CLI's database
            self.assertFalse(Path(tmp, "users").exists())


if __name__ == "__main__":
    unittest.main()
