"""Agent steps (offline): the probe asks what the first analysis left open, searches for each
question, re-runs the analysis and answers only from that question's verified quotes; the M11
pivot direction becomes a new idea version that is validated again and compared with the old one."""
import time
import unittest
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
from sv import m2_collect as col
from sv import m2_web as web
from sv.m1_idea import pivot_idea
from sv.m2_collect import save_posts
from sv.pipeline import report_json, validate
from tests.test_autocollect import Base, PlanningFake
from tests.test_pipeline import posts

TUTOR = ("hn_t0", "hn_t1")


class AgentFake(PlanningFake):
    """Adds the probe planner, the probe answer and the pivot prompts."""

    def __init__(self, plan_fails=False):
        super().__init__()
        self.plan_fails, self.probe_users, self.answer_users, self.pivot_users = plan_fails, [], [], []

    def route(self, system, user):
        if system.startswith("You review the evidence summary"):
            self.probe_users.append(user)
            if self.plan_fails:
                raise AssertionError("planner down")
            return {"questions": [
                {"question": "Do parents also struggle with this?", "kind": "segment", "why": "one user group dominates",
                 "cluster_ids": ["C001", "C999"], "hn_queries": ["probe tutor parents"], "subreddits": ["r/parenting"],
                 "stackexchange_sites": ["parenting", "nope"], "web_queries": []},
                {"question": "No search terms, so code drops it", "kind": "payment", "why": "x", "cluster_ids": []},
                {"question": "Is anyone paying for a workaround?", "kind": "payment", "why": "no payment signal",
                 "cluster_ids": [], "hn_queries": ["probe paying workaround"]},
                {"question": "Third one is over the limit", "kind": "coverage", "why": "x", "hn_queries": ["probe extra"]}]}
        if system.startswith("You answer ONE follow-up question"):
            self.answer_users.append(user)
            ids = [i for i in TUTOR if f"[{i}]" in user]
            return {"status": "answered", "answer": "Two parents describe unreliable tutors.",
                    "item_ids": ids + ["invented_id"]}
        if system.startswith("You rewrite a startup idea for a new direction"):
            self.pivot_users.append(user)
            return {"target_customer": "flatmates sharing a flat", "problem": "Utility bills are split unfairly",
                    "solution": "a web app that splits utility bills by usage", "changed": "focus on utility bills"}
        return super().route(system, user)


class ProbeTest(Base):
    def setUp(self):
        super().setUp()
        self.s = replace(self.s, probe=True)
        self.client = AgentFake()
        self.llm = type(self.llm)(self.s, self.db, self.client)
        self.queries = []
        tutor = [p for p in posts() if p.item_id in TUTOR]

        def hn(s, qs, per_query=50):
            self.queries.append(list(qs))
            return tutor if "probe tutor parents" in qs else []
        col.collect_hn = hn
        self._se = web.collect_stackexchange
        web.collect_stackexchange = lambda s, qs, sites, per_query=30: []
        save_posts(self.db, [p for p in posts() if p.item_id not in TUTOR])   # the idea is covered

    def tearDown(self):
        web.collect_stackexchange = self._se
        super().tearDown()

    def test_probe_asks_searches_reanalyses_and_answers(self):
        self.profile_and_idea()
        events = []
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True, progress=events.append)
        self.assertTrue(out["ok"], out)
        names = [x["stage"] for x in out["stages"]]
        self.assertEqual(names, ["extract", "cluster", "score", "idea_check", "probe", "extract", "cluster", "score",
                                 "idea_check", "probe_answer", "match", "compete", "report"])
        self.assertIn("TOP PAINS", self.client.probe_users[0])          # code-computed summary
        self.assertIn("target users:", self.client.probe_users[0])

        pr = report_json(self.db)["probes"]
        self.assertEqual([q["id"] for q in pr["questions"]], ["Q1", "Q2"])   # empty one dropped, limit 2
        q1, q2 = pr["questions"]
        self.assertEqual(q1["cluster_ids"], ["C001"])                     # invented cluster id dropped
        self.assertEqual(q1["subreddits"], ["parenting"])
        self.assertEqual(q1["stackexchange_sites"], ["parenting"])
        self.assertEqual((q1["collected"], q1["new"], q1["accepted"]), (2, 2, 2))
        self.assertEqual(q1["status"], "answered")
        self.assertEqual({c["item_id"] for c in q1["cited"]}, set(TUTOR))  # invented id dropped
        self.assertTrue(all(c["quote"] and c["source_url"] for c in q1["cited"]))
        self.assertEqual(q2["status"], "no_evidence")                     # nothing found -> no LLM call
        self.assertEqual(len(self.client.answer_users), 1)
        self.assertIn(["probe paying workaround"], self.queries)

        steps = [e["probe"].get("step") for e in events if "probe" in e]
        self.assertIn("plan", steps)
        self.assertIn("fetch:Q1", steps)
        md = Path(out["stages"][-1]["result"]["path"]).read_text(encoding="utf-8")
        self.assertIn("## Follow-up questions (agent step)", md)
        self.assertIn("### Q1 (segment): Do parents also struggle with this?", md)
        self.assertIn("**no evidence found**", md)

    def test_nothing_new_skips_the_rerun(self):
        col.collect_hn = lambda s, qs, per_query=50: []
        self.profile_and_idea()
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True)
        self.assertTrue(out["ok"], out)
        names = [x["stage"] for x in out["stages"]]
        self.assertEqual(names[3:], ["idea_check", "probe", "probe_answer", "match", "compete", "report"])
        self.assertEqual({q["status"] for q in report_json(self.db)["probes"]["questions"]}, {"no_evidence"})

    def test_planner_failure_does_not_fail_the_validation(self):
        self.client.plan_fails = True
        self.profile_and_idea()
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True)
        self.assertTrue(out["ok"], out)
        pr = report_json(self.db)["probes"]
        self.assertEqual(pr["status"], "failed")
        md = Path(out["stages"][-1]["result"]["path"]).read_text(encoding="utf-8")
        self.assertIn("could not be planned", md)

    def test_probe_off(self):
        self.s = replace(self.s, probe=False)
        self.profile_and_idea()
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True)
        self.assertNotIn("probe", [x["stage"] for x in out["stages"]])
        self.assertEqual(self.client.probe_users, [])


class PivotTest(Base):
    def setUp(self):
        super().setUp()
        self.client = AgentFake()
        self.llm = type(self.llm)(self.s, self.db, self.client)
        save_posts(self.db, posts())

    def wait(self, c, tid):
        for _ in range(300):
            task = c.get(f"/api/tasks/{tid}").json()
            if task["status"] in ("done", "failed"):
                return task
            time.sleep(0.05)
        self.fail("task did not finish")

    def test_pivot_creates_a_new_version_and_validates_it(self):
        c = TestClient(create_app(self.s, self.client))
        sid = c.post("/api/sessions").json()["session_id"]
        for text in ("I like personal finance and know Python.",
                     "About 12 hours per week, S$800 budget, I live in NTU hall.",
                     "Flatmates sharing a flat; a web app that splits shared bills.",
                     "We keep arguing about who owes what every month."):
            c.post(f"/api/sessions/{sid}/messages", json={"text": text})
        first = self.wait(c, c.post(f"/api/sessions/{sid}/validate", json={}).json()["task"]["id"])
        self.assertEqual(first["status"], "done", first)
        v1 = c.get(f"/api/sessions/{sid}").json()["idea"]["version"]

        r = c.post(f"/api/sessions/{sid}/pivot", json={"report_id": first["report_id"],
                                                         "direction": "Focus on unfair utility bill splits",
                                                         "quotes": ["Splitting rent and utility bills is annoying"],
                                                         "advice_id": "adv_x"})
        self.assertEqual(r.status_code, 201, r.text)
        idea = r.json()["idea"]
        self.assertEqual(idea["version"], v1 + 1)
        self.assertEqual(idea["problem"], "Utility bills are split unfairly")
        self.assertEqual(idea["pivot_from"]["report_id"], first["report_id"])
        self.assertEqual(idea["pivot_from"]["direction"], "Focus on unfair utility bill splits")
        self.assertIn("utility bills is annoying", self.client.pivot_users[0])

        second = self.wait(c, r.json()["task"]["id"])
        self.assertEqual(second["status"], "done", second)
        rep = c.get(f"/api/reports/{second['report_id']}").json()
        self.assertEqual(rep["idea_version"], v1 + 1)
        self.assertEqual(rep["report"]["idea"]["pivot_from"]["version"], v1)
        self.assertEqual(rep["report"]["previous"]["report_id"], first["report_id"])
        self.assertIn("verdict", rep["report"]["previous"])
        md = c.get(f"/api/reports/{second['report_id']}/export").text
        self.assertIn("## Pivot", md)
        self.assertIn("Focus on unfair utility bill splits", md)
        self.assertLess(md.index("## Pivot"), md.index("## Idea (M1)"))
        self.assertEqual([x["idea_version"] for x in c.get(f"/api/sessions/{sid}").json()["reports"]], [v1, v1 + 1])

    def test_pivot_checks(self):
        c = TestClient(create_app(self.s, self.client))
        sid = c.post("/api/sessions").json()["session_id"]
        self.assertEqual(c.post(f"/api/sessions/{sid}/pivot", json={"report_id": "rep_nope",
                                                                     "direction": "something else"}).status_code, 404)
        self.assertEqual(c.post(f"/api/sessions/{sid}/pivot", json={"report_id": "rep_nope",
                                                                     "direction": "x"}).status_code, 422)

    def test_pivot_falls_back_when_the_model_fails(self):
        class Down:
            def json(self, *a, **k):
                raise RuntimeError("DeepSeek call failed")
        out = pivot_idea(Down(), {"target_customer": "flatmates", "problem": "old", "solution": "app"},
                         "  Focus   on utility bills ")
        self.assertEqual(out["problem"], "Focus on utility bills")
        self.assertEqual((out["target_customer"], out["solution"]), ("flatmates", "app"))


if __name__ == "__main__":
    unittest.main()
