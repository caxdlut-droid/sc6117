"""Web API end to end, one app: conversation -> validation task -> report snapshot -> M11 advice
(the ../m11 router, mounted in the same app) -> confirm -> M9 landing / M10 pitch (generate,
render, edit, sign up). Fake DeepSeek, fake OpenAI and fake web, temp databases; no network."""
import json
import os
import re
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

import m9_m10
from app import create_app
from sv import m5_competitors as m5
from sv.config import Settings
from sv.m2_collect import save_posts
from sv11.config import Settings as M11Settings
from tests.test_pipeline import FakeDeepSeek, fake_web, posts

ITEM = re.compile(r"\[((?:reddit_t3_e|hn_t)\d+)\]")
ID_LINE = re.compile(r"^\[([^\]]+)\] ", re.M)


class FakeOpenAI:
    """M11's model (gpt-4.1-mini) faked: answers in the M11 schema, citing ids from the case."""

    def __init__(self, verdict="pivot"):
        self.verdict, self.calls = verdict, 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, *, model, temperature, messages, response_format):
        self.calls += 1
        ids = ID_LINE.findall(messages[1]["content"])
        v = self.verdict
        out = {"verdict": v, "confidence": "medium",
               "reasons": [{"claim": f"reason for {v}", "evidence_ids": ids[:2]}],
               "counter_evidence": [{"claim": "counterargument", "evidence_ids": ids[-1:]}],
               "pivot_target": "Serve hall committees instead of single flats" if v == "pivot" else None,
               "pivot_evidence_ids": ids[:1] if v == "pivot" else [],
               "key_gaps": ["no payment evidence"], "next_steps": ["interview 5 hall residents"]}
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(out)))],
                               usage=SimpleNamespace(prompt_tokens=1000, completion_tokens=200))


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
        self.s = Settings(probe=False, db_path=str(Path(self.tmp.name) / "sv.db"), embed_backend="tfidf", workers=2,
                          cluster_method="agglomerative", agglo_distance=0.6, max_web_pages=2)
        self._orig = {k: getattr(m5, k) for k in ("web_search", "fetch_page", "store_search", "store_low_reviews")}
        patch = {}
        fake_web(patch)
        for k, v in patch.items():
            setattr(m5, k, v)
        self.fake, self.openai = FakeDeepSeekApi(), FakeOpenAI()
        self.m11_s = M11Settings(db_path=":memory:")
        from unittest.mock import patch

        with patch.dict(os.environ, {"OPENAI_API_KEY": "fixture-only", "M9_IMAGE_MODEL": "gpt-image-2"}):
            self.c = TestClient(create_app(self.s, self.fake, m11_settings=self.m11_s, m11_client=self.openai))
        save_posts(self.c.app.state.spaces.get("local").db, posts())

    def tearDown(self):
        for k, v in self._orig.items():
            setattr(m5, k, v)
        self.c.close()
        self.c.app.state.executor.shutdown()
        self.c.app.state.spaces.get("local").db.conn.close()
        self.c.app.state.accounts.conn.close()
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
    def test_validate_report_advice_confirm_generate(self):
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

        # M11 (../m11, same app): converts the report, 3 runs, majority vote, cached by report
        self.assertTrue(self.c.get("/api/health").json()["m11"]["key_set"])
        adv = self.c.post("/api/m11/advice", json={"report": rep["report"], "report_id": rid})
        self.assertEqual(adv.status_code, 200, adv.text)
        adv = adv.json()
        self.assertEqual((adv["verdict"], adv["report_id"]), ("pivot", rid))
        self.assertTrue(adv["pivot_target"])
        calls = self.openai.calls
        self.assertEqual(calls, 3)
        again = self.c.post("/api/m11/advice", json={"report": rep, "report_id": rid}).json()  # whole response ok
        self.assertEqual((again["advice_id"], self.openai.calls), (adv["advice_id"], calls))
        self.assertEqual(self.c.get(f"/api/m11/advice/{adv['advice_id']}").json()["verdict"], "pivot")
        self.assertIn("M11Advice", self.c.get("/api/m11/static/m11-advice.js").text)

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
        # Hero generation is separate from copy and idempotent for the same page.
        import base64
        from unittest.mock import patch

        hero_path = f"/api/generations/{land['id']}/hero"
        self.assertEqual(self.c.get(hero_path).status_code, 404)
        with patch("app.generate_hero_image", side_effect=RuntimeError("fixture provider unavailable")):
            self.assertEqual(self.c.post(hero_path).status_code, 502)
            self.assertEqual(self.c.get(f"/api/generations/{land['id']}/html").status_code, 200)
        jpeg = b"\xff\xd8\xfffixture-hero"
        with patch("app.generate_hero_image", return_value=base64.b64encode(jpeg).decode()) as image_api:
            self.assertEqual(self.c.post(hero_path).status_code, 200)
            self.assertEqual(self.c.post(hero_path).status_code, 200)
            image_api.assert_called_once()
            self.assertIn("Report-derived visual cues", image_api.call_args.args[0])
        self.assertEqual(self.c.get(hero_path).content, jpeg)
        self.assertIn(hero_path, self.c.get(f"/api/generations/{land['id']}/html").text)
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
        self.assertEqual(deck.count('class="slide'), 3)
        self.assertEqual(self.c.post(f"/api/generations/{pitch['id']}/signups",
                                     json={"email": "a@b.co"}).status_code, 400)

        # the same request returns the existing asset; edits become new versions
        again = self.c.post("/api/generations", json={"confirmed_id": cid, "kind": "landing"}).json()
        self.assertEqual((again["id"], again["version"]), (land["id"], 1))
        edited = dict(lc, headline="Never argue about bills again", page_options={"announcement": "Pilot signups open"})
        r = self.c.put(f"/api/generations/{land['id']}", json={"content": edited})
        self.assertEqual((r.json()["version"], r.json()["source"]), (2, "edit"))
        self.assertTrue(r.json()["content"]["pricing"]["is_assumption"])
        self.assertEqual(self.c.get(f"/api/generations/{land['id']}?version=1").json()["content"]["headline"],
                         "Split hall bills without the spreadsheet")
        bad = self.c.put(f"/api/generations/{land['id']}", json={"content": {"headline": "only"}})
        self.assertEqual(bad.status_code, 422)
        regen = self.c.post("/api/generations", json={"confirmed_id": cid, "kind": "landing", "regenerate": True})
        self.assertEqual(regen.json()["version"], 3)
        self.assertEqual(regen.json()["content"]["page_options"]["announcement"], "Pilot signups open")

        self.assertEqual(pitch["style"], land["style"])
        self.assertEqual(rep["style"], land["style"])
        from unittest.mock import patch
        from sv.llm import StructureError

        with patch.object(m9_m10, "generate", side_effect=StructureError("invalid output")):
            failed = self.c.post("/api/generations", json={"confirmed_id": cid, "kind": "pitch", "regenerate": True})
            self.assertEqual(failed.status_code, 502)
            self.assertEqual(self.c.get(f"/api/generations/{pitch['id']}").json()["version"], 1)
            conf2 = self.c.post(f"/api/sessions/{sid}/confirm", json={"report_id": task2["report_id"]}).json()
            draft = self.c.post("/api/generations", json={"confirmed_id": conf2["id"], "kind": "pitch"})
            self.assertEqual(draft.status_code, 201, draft.text)
            self.assertEqual(draft.json()["source"], "draft")
            self.assertEqual(len(draft.json()["content"]["slides"]), 6)

        # changing the idea makes earlier reports stale for confirmation
        out = self.say(sid, "Actually the target customer is exchange students.", about="idea")
        self.assertEqual((out["idea"]["version"], out["idea"]["target_customer"]), (3, "exchange students"))
        self.assertTrue(out["idea"]["problem"])                      # unchanged fields carried over
        stale = self.c.post(f"/api/sessions/{sid}/confirm", json={"report_id": task2["report_id"]})
        self.assertEqual(stale.status_code, 409)
        self.assertTrue(self.c.get("/api/usage").json())

    def test_duplicate_submission_and_m11_switch(self):
        sid = self.ready_session()
        store = self.c.app.state.spaces.get("local").store
        ses = store.get_session(sid)
        running = store.create_task(sid, "validate")
        ses["active_task"] = running["id"]
        store.save_session(ses)
        r = self.c.post(f"/api/sessions/{sid}/validate", json={})
        self.assertEqual((r.status_code, r.json()["duplicate"], r.json()["task"]["id"]), (202, True, running["id"]))

        off = TestClient(create_app(self.s, self.fake, m11_settings=M11Settings(db_path=self.m11_s.db_path,
                                                                             enabled=False), m11_client=self.openai))
        rid = store.save_report(sid, 2, {"pains": [], "idea_check": {"verdict": "supported"}}, "# r")
        self.assertEqual(off.post("/api/m11/advice", json={"report": {"pains": []}}).status_code, 503)
        try:
            self.assertEqual(off.get(f"/api/reports/{rid}/export").text, "# r")   # saving still works
        finally:
            off.close()
            off.app.state.executor.shutdown()
            off.app.state.spaces.get("local").db.conn.close()
            off.app.state.accounts.conn.close()


if __name__ == "__main__":
    unittest.main()
