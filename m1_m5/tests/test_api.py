"""Web API end to end: conversation -> validation task -> report snapshot ->
confirm -> M9 landing / M10 pitch (generate, render, edit, sign up). Fake DeepSeek and
fake web, temp database and working directory; no network."""
import os
import re
import tempfile
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
import m9_m10
from sv import m5_competitors as m5
from sv.config import Settings
from sv.db import Database
from sv.m2_collect import save_posts
from sv.sessions import Store
from tests.test_pipeline import FakeDeepSeek, fake_web, posts

ITEM = re.compile(r"\[((?:reddit_t3_e|hn_t)\d+)\]")


class FakeDeepSeekApi(FakeDeepSeek):
    """Pipeline fake + the idea follow-up and the M9 / M10 prompts."""

    def route(self, system, user):
        if system.startswith("You record a founder's startup idea") and "exchange students" in user:
            return {"target_customer": "exchange students", "problem": None, "solution": None,
                    "follow_up_questions": []}
        if system.startswith("You record a founder's startup idea") and "who owes" in user:
            return {"target_customer": "flatmates sharing a flat",
                    "problem": "Tracking and splitting shared household expenses among flatmates is tedious",
                    "solution": "a web app that splits shared bills", "follow_up_questions": []}
        ids = ITEM.findall(user)
        if system.startswith("You write the copy for a one-page customer landing page"):
            return {"product_name": "HallSplit", "headline": "Split hall bills without the spreadsheet",
                    "subheadline": "For flatmates who share rent, utilities and groceries.",
                    "problem_points": [{"text": "Tracking shared bills by hand is tedious", "evidence_ids": ids[:2]},
                                       {"text": "Everyone loses track of who paid", "evidence_ids": ["invented_9"]}],
                    "solution": "A web app that splits shared bills.",
                    "features": [{"title": "Groups", "description": "One group per flat"},
                                 {"title": "Splits", "description": "Equal or custom"},
                                 {"title": "Balances", "description": "Who owes whom"},
                                 {"title": "Extra", "description": "should be cut"}],
                    "pricing": {"text": "S$3 one-time", "is_assumption": False},
                    "cta_text": "Join the waitlist", "signup_question": "Why would you use it?"}
        if system.startswith("You write a 6-slide browser pitch"):
            mk = lambda key, text, ev, a=False: {"key": key, "title": key.title(), "speaker_note": "note",  # noqa: E731
                                                  "bullets": [{"text": text, "evidence_ids": ev, "is_assumption": a}]}
            return {"title": "HallSplit", "slides": [
                mk("solution", "A web ledger for flats", []),          # out of order on purpose
                mk("problem", "5 flatmates describe tedious tracking", ids[:1]),
                mk("customer", "300 hall residents reachable", []),    # uncited number -> assumption
                mk("competition", "SplitPal charges S$4.98 per month", []),
                mk("founder_fit", "Founder builds Flask apps", [], True),
                mk("next_steps", "Run a one-week waitlist test", [], True)]}
        return super().route(system, user)


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)                      # the report stage writes outputs/report.md here
        self.s = Settings(db_path=str(Path(self.tmp.name) / "sv.db"), embed_backend="tfidf", workers=2,
                          cluster_method="agglomerative", agglo_distance=0.6, max_web_pages=2)
        self._orig = {k: getattr(m5, k) for k in ("web_search", "fetch_page", "store_search", "store_low_reviews")}
        patch = {}
        fake_web(patch)
        for k, v in patch.items():
            setattr(m5, k, v)
        self.fake = FakeDeepSeekApi()
        self.c = TestClient(create_app(self.s, self.fake))
        save_posts(Database(self.s.db_path), posts())

    def tearDown(self):
        for k, v in self._orig.items():
            setattr(m5, k, v)
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def say(self, sid, text, about="auto", status=200):
        r = self.c.post(f"/api/sessions/{sid}/messages", json={"text": text, "about": about})
        self.assertEqual(r.status_code, status, r.text)
        return r.json()

    def ready_session(self):
        sid = self.c.post("/api/sessions").json()["session_id"]
        self.say(sid, "I like personal finance and know Python.")
        self.say(sid, "About 12 hours per week, S$800 budget, I live in NTU hall.")
        self.say(sid, "Flatmates sharing a flat; a web app that splits shared bills.")
        self.say(sid, "We keep arguing about who owes what every month.")
        return sid

    def validate(self, sid, **body):
        r = self.c.post(f"/api/sessions/{sid}/validate", json={"domain": "shared living", **body})
        self.assertEqual(r.status_code, 202, r.text)
        tid = r.json()["task"]["id"]
        for _ in range(600):                                    # poll like a client would
            task = self.c.get(f"/api/tasks/{tid}").json()
            if task["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        self.assertEqual(task["status"], "done", task)
        return task

    # ------------------------------------------------------------------ layer 1
    def test_conversation_builds_profile_then_idea_versions(self):
        self.assertIn("Startup Validator", self.c.get("/").text)
        r = self.c.post("/api/sessions")
        self.assertEqual(r.status_code, 201)
        sid = r.json()["session_id"]
        self.assertTrue(r.json()["questions"])
        out = self.say(sid, "I like personal finance and know Python.")
        self.assertEqual(out["stage"], "profile")
        self.assertIn("budget_sgd", out["missing"])                  # unknown stays unknown
        out = self.say(sid, "About 12 hours per week, S$800 budget, I live in NTU hall.")
        self.assertEqual((out["stage"], out["missing"]), ("idea", []))
        self.assertIn("describe your idea", out["questions"][0])
        # validation needs an idea with a problem
        self.assertEqual(self.c.post(f"/api/sessions/{sid}/validate", json={}).status_code, 409)
        out = self.say(sid, "Flatmates sharing a flat; a web app that splits shared bills.")
        self.assertEqual((out["idea"]["version"], out["idea"]["missing"]), (1, ["problem"]))
        self.assertEqual(out["questions"], ["What exactly goes wrong today?"])
        out = self.say(sid, "We keep arguing about who owes what every month.")
        self.assertEqual((out["idea"]["version"], out["stage"], out["idea"]["missing"]), (2, "ready", []))
        # profile edits; unknown fields are rejected
        r = self.c.patch(f"/api/sessions/{sid}/profile", json={"changes": {"hours_per_week": 15}})
        self.assertEqual(r.json()["profile"]["hours_per_week"], 15)
        self.assertEqual(self.c.patch(f"/api/sessions/{sid}/profile", json={"changes": {"age": 3}}).status_code, 422)
        # input size limit
        self.say(sid, "x" * (self.s.max_input_chars + 1), status=413)
        self.assertEqual(self.c.get("/api/sessions/nope").status_code, 404)

    # ------------------------------------------------------------------ layers 2 and 3
    def test_validate_report_confirm_generate(self):
        sid = self.ready_session()
        task = self.validate(sid)
        self.assertEqual([x["stage"] for x in task["stages"]],
                         ["extract", "cluster", "score", "idea_check", "match", "compete", "report"])
        rid = task["report_id"]
        rep = self.c.get(f"/api/reports/{rid}").json()
        self.assertEqual((rep["session_id"], rep["idea_version"]), (sid, 2))
        self.assertEqual(rep["report"]["idea"]["version"], 2)
        self.assertEqual(rep["report"]["idea_check"]["verdict"], "supported")
        self.assertTrue(rep["report"]["pains"])
        md = self.c.get(f"/api/reports/{rid}/export")
        self.assertIn("attachment", md.headers["content-disposition"])
        self.assertIn(f"for session {sid}, idea version 2", md.text)

        # a second validation reuses the evidence base (idea stages only) and makes a new snapshot
        task2 = self.validate(sid)
        self.assertEqual([x["stage"] for x in task2["stages"]], ["score", "idea_check", "match", "compete", "report"])
        self.assertNotEqual(task2["report_id"], rid)
        self.assertEqual(len(self.c.get(f"/api/sessions/{sid}").json()["reports"]), 2)

        # confirm, then generate
        conf = self.c.post(f"/api/sessions/{sid}/confirm", json={"report_id": rid})
        self.assertEqual(conf.status_code, 201, conf.text)
        cid = conf.json()["id"]
        self.assertEqual(conf.json()["idea_version"], 2)

        land = self.c.post("/api/generations", json={"confirmed_id": cid, "kind": "landing"}).json()
        lc = land["content"]
        self.assertTrue(lc["pricing"]["is_assumption"])            # price is always an assumption
        self.assertEqual(len(lc["features"]), 3)
        self.assertEqual(lc["problem_points"][1]["evidence_ids"], [])   # invented id removed
        self.assertTrue(lc["problem_points"][1]["unverified"])
        page = self.c.get(f"/api/generations/{land['id']}/html").text
        self.assertIn("Split hall bills without the spreadsheet", page)
        self.assertIn("assumption, not yet validated", page)
        self.assertIn(f"/api/generations/{land['id']}/signups", page)
        # sign-ups
        self.assertEqual(self.c.post(f"/api/generations/{land['id']}/signups",
                                     json={"email": "a@b.co", "reason": "I hate the spreadsheet"}).status_code, 201)
        self.assertEqual(self.c.post(f"/api/generations/{land['id']}/signups",
                                     json={"email": "not-an-email"}).status_code, 422)
        self.assertEqual(self.c.get(f"/api/generations/{land['id']}/signups").json()["signups"], 1)

        pitch = self.c.post("/api/generations", json={"confirmed_id": cid, "kind": "pitch"}).json()
        slides = pitch["content"]["slides"]
        self.assertEqual([x["key"] for x in slides], list(m9_m10.SLIDE_ORDER))      # template order
        cust = next(x for x in slides if x["key"] == "customer")
        self.assertTrue(cust["bullets"][0]["is_assumption"])                    # uncited number
        deck = self.c.get(f"/api/generations/{pitch['id']}/html").text
        self.assertIn("Full screen", deck)
        self.assertEqual(deck.count('class="slide'), 6)
        self.assertEqual(self.c.post(f"/api/generations/{pitch['id']}/signups",
                                     json={"email": "a@b.co"}).status_code, 400)

        # the same request returns the existing asset; edits become new versions
        again = self.c.post("/api/generations", json={"confirmed_id": cid, "kind": "landing"}).json()
        self.assertEqual((again["id"], again["version"]), (land["id"], 1))
        edited = dict(lc, headline="Never argue about bills again")
        r = self.c.put(f"/api/generations/{land['id']}", json={"content": edited})
        self.assertEqual((r.json()["version"], r.json()["source"]), (2, "edit"))
        self.assertTrue(r.json()["content"]["pricing"]["is_assumption"])
        self.assertEqual(self.c.get(f"/api/generations/{land['id']}?version=1").json()["content"]["headline"],
                         "Split hall bills without the spreadsheet")
        bad = self.c.put(f"/api/generations/{land['id']}", json={"content": {"headline": "only"}})
        self.assertEqual(bad.status_code, 422)
        regen = self.c.post("/api/generations", json={"confirmed_id": cid, "kind": "landing", "regenerate": True})
        self.assertEqual(regen.json()["version"], 3)

        # changing the idea makes earlier reports stale for confirmation
        out = self.say(sid, "Actually the target customer is exchange students.", about="idea")
        self.assertEqual((out["idea"]["version"], out["idea"]["target_customer"]), (3, "exchange students"))
        self.assertTrue(out["idea"]["problem"])                      # unchanged fields carried over
        stale = self.c.post(f"/api/sessions/{sid}/confirm", json={"report_id": task2["report_id"]})
        self.assertEqual(stale.status_code, 409)
        self.assertTrue(self.c.get("/api/usage").json())

    def test_duplicate_submission_and_no_m11_endpoint(self):
        sid = self.ready_session()
        store = Store(Database(self.s.db_path))
        ses = store.get_session(sid)
        running = store.create_task(sid, "validate")
        ses["active_task"] = running["id"]
        store.save_session(ses)
        r = self.c.post(f"/api/sessions/{sid}/validate", json={})
        self.assertEqual((r.status_code, r.json()["duplicate"], r.json()["task"]["id"]), (202, True, running["id"]))

        rid = store.save_report(sid, 2, {"pains": [], "idea_check": {"verdict": "supported"}}, "# r")
        self.assertEqual(self.c.post(f"/api/reports/{rid}/advice").status_code, 404)   # M11 removed
        self.assertEqual(self.c.get(f"/api/reports/{rid}/export").text, "# r")
        self.assertNotIn("m11_enabled", self.c.get("/api/health").json())


if __name__ == "__main__":
    unittest.main()
