"""Auto-collect on validate (offline): the LLM only proposes search terms, code finds the
apps and fetches the posts; covered ideas skip collection; too few posts -> one expansion
round, then "evidence coverage insufficient" in the report instead of an error; network
failures are explained per source. All network calls are replaced by fakes."""
import os
from dataclasses import replace
import tempfile
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
from sv import m2_collect as col
from sv import m5_competitors as m5
from sv.config import Settings
from sv.db import Database
from sv.embed import Embedder
from sv.llm import LLM
from sv.m1_profile import run_interview
from sv.m2_autocollect import auto_collect, classify_error, explain
from sv.m2_collect import save_posts
from sv.pipeline import report_json, set_idea, validate
from tests.test_api import FakeDeepSeekApi
from tests.test_pipeline import fake_web, posts

PROBLEM = "Tracking and splitting shared household expenses among flatmates is tedious"


class PlanningFake(FakeDeepSeekApi):
    """Adds the search-plan prompt; records what the planner was asked."""

    def __init__(self):
        super().__init__()
        self.plans = []

    def route(self, system, user):
        if system.startswith("You decide WHERE to look for public complaints"):
            self.plans.append(user)
            if "PREVIOUSLY USED" in user:   # expansion round: tries to repeat one used term
                return {"domain": "shared living expenses", "hn_queries": ["split bills app", "roommate rent tracker"],
                        "app_search_terms": ["household budget"], "app_category": "Finance"}
            return {"domain": "shared living expenses", "hn_queries": ["split bills app", "flatmate expenses"],
                    "app_search_terms": ["bill splitter"], "app_category": "Finance"}
        return super().route(system, user)


class FakeSources:
    """Stand-ins for the three collectors. Each round hands out the next slice of the fixture
    posts, split by source; `fail` makes a source record a network error and return nothing."""

    def __init__(self, fail=()):
        self.fail, self.calls = set(fail), []
        data = posts()
        self.pool = {"hackernews": [p for p in data if p.platform == "hackernews"],
                     "googleplay": [p for p in data if p.platform == "reddit"], "appstore": []}

    def _take(self, source, target, n):
        self.calls.append((source, target))
        if source in self.fail:
            col._fail(source, target, "ConnectionError: Max retries exceeded (Failed to resolve host)")
            return []
        out, self.pool[source] = self.pool[source][:n], self.pool[source][n:]
        return out

    def install(self, store):
        store["collect_hn"] = lambda s, qs, per_query=50: self._take("hackernews", ", ".join(qs), 3)
        store["collect_play"] = lambda s, ids, per_score=100: self._take("googleplay", ", ".join(ids), 3)
        store["collect_apple"] = lambda s, ids, pages=3, **k: self._take("appstore", ", ".join(ids), 3)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.s = Settings(probe=False, db_path=str(Path(self.tmp.name) / "sv.db"), embed_backend="tfidf", workers=2,
                          cluster_method="agglomerative", agglo_distance=0.6, max_web_pages=2,
                          autocollect_min_posts=8)
        self.db = Database(self.s.db_path)
        self.client = PlanningFake()
        self.llm, self.emb = LLM(self.s, self.db, self.client), Embedder(self.s, self.db)
        self._m5 = {k: getattr(m5, k) for k in ("web_search", "fetch_page", "store_search", "store_low_reviews")}
        self._col = {k: getattr(col, k) for k in ("collect_hn", "collect_play", "collect_apple")}
        patch = {}
        fake_web(patch)
        for k, v in patch.items():
            setattr(m5, k, v)
        self.sources = FakeSources()
        self.use_sources(self.sources)

    def use_sources(self, src):
        p = {}
        src.install(p)
        for k, v in p.items():
            setattr(col, k, v)

    def tearDown(self):
        for k, v in self._m5.items():
            setattr(m5, k, v)
        for k, v in self._col.items():
            setattr(col, k, v)
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def profile_and_idea(self, problem=PROBLEM):
        answers = iter(["About 12 hours per week, S$800 budget, I live in NTU hall."] * 5)
        run_interview(self.llm, self.emb, self.db, self.s, ask=lambda q: next(answers),
                      say=lambda m: None, first_answer="I like personal finance and know Python.")
        set_idea(self.db, target_customer="flatmates sharing a flat", problem=problem,
                 solution="a web app that splits shared bills")


class ErrorTextTest(unittest.TestCase):
    def test_classify_and_explain(self):
        self.assertEqual(classify_error("ProxyError: request blocked: no rule allows host"), "blocked")
        self.assertEqual(classify_error("ReadTimeout: read timed out"), "timeout")
        self.assertEqual(classify_error("ConnectionError: Max retries exceeded"), "network")
        self.assertEqual(classify_error("HTTPError: 429 Too Many Requests"), "rate_limited")
        self.assertEqual(classify_error("HTTPError: 503 Server Error"), "http")
        self.assertEqual(classify_error("403 Client Error: Forbidden for url"), "forbidden")
        zh = explain("googleplay", "ConnectionError: Max retries exceeded", "zh")
        self.assertIn("Google Play", zh)
        self.assertIn("无法访问 play.google.com", zh)
        en = explain("hackernews", "request blocked: no rule allows host", "en")
        self.assertIn("hn.algolia.com", en)
        self.assertIn("skipped this round", en)


class LlmErrorTextTest(unittest.TestCase):
    def test_balance_error_is_explained(self):
        from sv.pipeline import explain_llm_error
        msg = explain_llm_error("DeepSeek call failed (m3_annotate): Error code: 402 - Insufficient Balance")
        self.assertIn("余额不足", msg)
        self.assertIn("Error code: 402", msg)
        self.assertEqual(explain_llm_error("other"), "other")


class AutoCollectTest(Base):
    def test_empty_database_collects_two_rounds_then_analyses(self):
        self.profile_and_idea()
        events = []
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True, progress=events.append)
        self.assertTrue(out["ok"], out)
        names = [x["stage"] for x in out["stages"]]
        self.assertEqual(names[:3], ["collect", "extract", "cluster"])
        self.assertEqual(names[-1], "report")
        self.assertEqual(names.count("collect"), 1)              # collected once, no loop

        cov = out["stages"][0]["result"]
        self.assertEqual(cov["reason"], "database empty")
        self.assertEqual(cov["round"], 2)                         # round 1 found 6 < 8 -> expanded
        self.assertEqual(cov["found"], 8)        # 6 in round 1, 2 more in round 2
        self.assertEqual(cov["status"], "sufficient")
        self.assertEqual(cov["sources"]["hackernews"]["found"] + cov["sources"]["googleplay"]["found"], 8)
        # the expansion prompt lists the used terms, and a repeated term is dropped by code
        self.assertIn("PREVIOUSLY USED", self.client.plans[1])
        self.assertEqual(cov["queries"][1]["hn_queries"], ["roommate rent tracker"])
        # apps come from the store search, not from the LLM
        self.assertEqual({a["app_id"] for a in cov["apps"]}, {"com.splitpal", "999"})
        self.assertIn(("googleplay", "com.splitpal"), self.sources.calls)

        # progress: the collect stage and per-source counts were reported while running
        steps = [e["collect"]["step"] for e in events if "collect" in e]
        self.assertIn("plan", steps)
        self.assertIn("fetch:hackernews", steps)
        self.assertEqual(steps[-1], "done")

        rep = report_json(self.db)
        self.assertEqual(rep["evidence_coverage"]["status"], "sufficient")
        self.assertTrue(rep["evidence_coverage"]["verdict_after"])
        md = Path(out["stages"][-1]["result"]["path"]).read_text(encoding="utf-8")
        self.assertIn("## Evidence coverage (auto-collect)", md)
        self.assertNotIn("证据覆盖不足", md)
        logged = self.db.query("SELECT source FROM collect_log WHERE source LIKE 'auto:%'")
        self.assertTrue(logged)

    def test_covered_idea_skips_collection(self):
        save_posts(self.db, posts())
        self.profile_and_idea()
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True)
        self.assertTrue(out["ok"], out)
        self.assertNotIn("collect", [x["stage"] for x in out["stages"]])
        self.assertEqual(self.sources.calls, [])
        self.assertEqual(self.client.plans, [])
        self.assertEqual(report_json(self.db)["evidence_coverage"]["status"], "covered")

    def test_uncovered_idea_collects_and_reruns_evidence(self):
        save_posts(self.db, posts()[:4])            # some bill posts, too few for a supported verdict
        self.profile_and_idea()
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True)
        self.assertTrue(out["ok"], out)
        names = [x["stage"] for x in out["stages"]]
        i = names.index("collect")
        self.assertEqual(names[i - 1], "idea_check")
        self.assertEqual(names[i:i + 5], ["collect", "extract", "cluster", "score", "idea_check"])
        self.assertTrue(out["stages"][i]["result"]["reason"].startswith("idea check:"))

    def test_insufficient_after_two_rounds_is_noted_not_an_error(self):
        self.s = replace(self.s, autocollect_min_posts=500)
        self.profile_and_idea()
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True)
        self.assertTrue(out["ok"], out)
        cov = report_json(self.db)["evidence_coverage"]
        self.assertEqual(cov["status"], "insufficient")
        self.assertEqual(cov["round"], 2)
        md = Path(out["stages"][-1]["result"]["path"]).read_text(encoding="utf-8")
        self.assertIn("证据覆盖不足", md)

    def test_network_failure_everywhere_gives_clear_messages_and_a_report(self):
        self.use_sources(FakeSources(fail={"hackernews", "googleplay", "appstore"}))

        def down(q, n=3):
            raise ConnectionError("HTTPSConnectionPool: Max retries exceeded")
        m5.store_search = down
        self.profile_and_idea()
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True)
        self.assertTrue(out["ok"], out)              # not an error: the report says why it is thin
        by = {x["stage"]: x for x in out["stages"]}
        for st in ("cluster", "score", "match", "compete"):
            self.assertTrue(by[st].get("skipped"), st)
        cov = by["collect"]["result"]
        self.assertEqual(cov["found"], 0)
        self.assertEqual(cov["status"], "insufficient")
        text = " ".join(cov["messages"])
        self.assertIn("hn.algolia.com", text)
        self.assertIn("App Store app search", text)
        self.assertIn("Check the network", text)
        md = Path(by["report"]["result"]["path"]).read_text(encoding="utf-8")
        self.assertIn("证据覆盖不足", md)
        self.assertIn("network connection failed", md)

    def test_chinese_idea_gets_chinese_messages(self):
        self.use_sources(FakeSources(fail={"hackernews"}))
        self.profile_and_idea()
        set_idea(self.db, problem="合租时记账分摊很麻烦，总算不清谁欠谁")
        from sv.m1_idea import latest_idea
        res = auto_collect(self.llm, self.db, self.s, latest_idea(self.db), "test")
        self.assertEqual(res["lang"], "zh")
        self.assertTrue(any("网络连接失败" in m for m in res["messages"]))


class ApiAutoCollectTest(Base):
    def test_validate_on_empty_database_reports_collection_progress(self):
        c = TestClient(create_app(self.s, self.client))
        sid = c.post("/api/sessions").json()["session_id"]
        for text in ("I like personal finance and know Python.",
                     "About 12 hours per week, S$800 budget, I live in NTU hall.",
                     "Flatmates sharing a flat; a web app that splits shared bills.",
                     "We keep arguing about who owes what every month."):
            self.assertEqual(c.post(f"/api/sessions/{sid}/messages", json={"text": text}).status_code, 200)
        r = c.post(f"/api/sessions/{sid}/validate", json={})
        self.assertEqual(r.status_code, 202, r.text)
        tid = r.json()["task"]["id"]
        for _ in range(200):
            task = c.get(f"/api/tasks/{tid}").json()
            if task["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        self.assertEqual(task["status"], "done", task)
        self.assertEqual(task["stages"][0]["stage"], "collect")
        self.assertIn("googleplay", task["collect"]["sources"])
        self.assertIsNone(task["current"])
        rep = c.get(f"/api/reports/{task['report_id']}").json()["report"]
        self.assertIn(rep["evidence_coverage"]["status"], ("sufficient", "insufficient"))

    def test_auto_collect_can_be_switched_off(self):
        c = TestClient(create_app(self.s, self.client))
        sid = c.post("/api/sessions").json()["session_id"]
        for text in ("I like personal finance and know Python.",
                     "About 12 hours per week, S$800 budget, I live in NTU hall.",
                     "Flatmates sharing a flat; a web app that splits shared bills.",
                     "We keep arguing about who owes what every month."):
            c.post(f"/api/sessions/{sid}/messages", json={"text": text})
        tid = c.post(f"/api/sessions/{sid}/validate", json={"auto_collect": False}).json()["task"]["id"]
        for _ in range(200):
            task = c.get(f"/api/tasks/{tid}").json()
            if task["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        self.assertEqual(task["status"], "failed")          # old behaviour: empty database
        self.assertIn("No accepted pain items", task["error"])
        self.assertEqual(self.sources.calls, [])


if __name__ == "__main__":
    unittest.main()
