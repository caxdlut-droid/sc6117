"""Speed and experience (offline): non-English ideas are matched through an English translation,
the same search within 24 h reuses the saved posts, and the task shows intermediate results."""
import json
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from sv.m1_idea import latest_idea, needs_translation
from sv.m2_autocollect import auto_collect
from sv.m2_collect import save_posts
from sv.pipeline import report_json, set_idea, validate
from tests.test_autocollect import Base, FakeSources, PlanningFake
from tests.test_pipeline import posts

ZH = "合租时记账分摊很麻烦，总算不清谁欠谁"
EN = "Splitting shared bills with flatmates is tedious and nobody knows who owes what"


class TranslatingFake(PlanningFake):
    def __init__(self):
        super().__init__()
        self.match_users = []

    def route(self, system, user):
        if system.startswith("Translate the text into plain English"):
            return {"english": EN}
        if "CLUSTERS" in user and "IDEA" in user:
            self.match_users.append(user)
        return super().route(system, user)


class TranslationTest(Base):
    def test_detects_non_latin_text(self):
        self.assertTrue(needs_translation(ZH))
        self.assertTrue(needs_translation("用 Splitwise 分账很麻烦"))
        self.assertFalse(needs_translation(EN))
        self.assertFalse(needs_translation("Café bills in Zürich"))

    def test_chinese_idea_is_matched_in_english(self):
        self.client = TranslatingFake()
        self.llm = type(self.llm)(self.s, self.db, self.client)
        save_posts(self.db, posts())
        self.profile_and_idea(problem=ZH)
        out = validate(self.llm, self.emb, self.db, self.s)
        self.assertTrue(out["ok"], out)
        ic = report_json(self.db)["idea_check"]
        self.assertEqual(ic["query_en"], EN)
        self.assertTrue(ic["query"].startswith(ZH))
        self.assertIn(f"(English: {EN})", self.client.match_users[-1])

    def test_english_idea_is_not_translated(self):
        save_posts(self.db, posts())
        self.profile_and_idea()
        validate(self.llm, self.emb, self.db, self.s)
        self.assertIsNone(report_json(self.db)["idea_check"]["query_en"])


class ReuseTest(Base):
    def run_once(self):
        return auto_collect(self.llm, self.db, self.s, latest_idea(self.db), "test")

    def test_same_search_within_24h_is_reused(self):
        self.profile_and_idea()
        first = self.run_once()
        calls = len(self.sources.calls)
        self.assertGreater(calls, 0)
        second = self.run_once()
        self.assertEqual(len(self.sources.calls), calls)            # nothing fetched again
        self.assertEqual(second["found"], first["found"])
        self.assertEqual(second["new_posts"], 0)
        self.assertTrue(second["reused_at"])
        self.assertIn("Reused the posts collected", second["messages"][0])

    def test_reuse_expires_and_can_be_switched_off(self):
        self.profile_and_idea()
        self.run_once()
        for r in self.db.query("SELECT key, data FROM meta WHERE key LIKE 'reuse:%'"):
            d = json.loads(r["data"])
            d["at"] = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
            self.db.put_json("meta", "key", r["key"], d)
        calls = len(self.sources.calls)
        self.run_once()
        self.assertGreater(len(self.sources.calls), calls)           # older than 24 h -> fetched again
        self.s = replace(self.s, autocollect_reuse_hours=0)
        calls = len(self.sources.calls)
        self.run_once()
        self.assertGreater(len(self.sources.calls), calls)

    def test_failed_searches_are_not_reused(self):
        self.use_sources(FakeSources(fail={"hackernews", "googleplay", "appstore"}))
        self.profile_and_idea()
        self.run_once()
        self.use_sources(self.sources)
        res = self.run_once()
        self.assertFalse(res.get("reused_at"))
        self.assertGreater(res["found"], 0)


class PreviewTest(Base):
    def test_task_gets_intermediate_results(self):
        save_posts(self.db, posts())
        self.profile_and_idea()
        events = []
        out = validate(self.llm, self.emb, self.db, self.s, progress=events.append)
        self.assertTrue(out["ok"], out)
        previews = [e["preview"] for e in events if "preview" in e]
        self.assertGreaterEqual(len(previews), 4)                    # extract, score, idea check, match
        self.assertGreater(previews[0]["accepted"], 0)
        self.assertEqual(previews[0]["pains"], [])                   # nothing scored yet after extract
        scored = next(p for p in previews if p["pains"])
        top = scored["pains"][0]
        self.assertTrue(top["quote"] and top["source_url"])
        self.assertIn("emotion", top)
        self.assertTrue(previews[-1]["idea_check"]["verdict"])
        # the previews come before the report stage starts
        first_preview = next(i for i, e in enumerate(events) if "preview" in e)
        report_start = next(i for i, e in enumerate(events) if e.get("current") == "report")
        self.assertLess(first_preview, report_start)


class ReportViewTest(Base):
    def test_pain_map_and_printable_report(self):
        from fastapi.testclient import TestClient
        from app import create_app
        save_posts(self.db, posts())
        self.profile_and_idea()
        validate(self.llm, self.emb, self.db, self.s)
        rep = report_json(self.db)
        self.assertTrue(rep["pain_map"])
        self.assertTrue(all({"n_authors", "emotion", "evidence_score", "matches_idea"} <= set(d) for d in rep["pain_map"]))
        matched = set(rep["idea_check"]["matched_cluster_ids"])
        self.assertTrue(matched <= {d["cluster_id"] for d in rep["pain_map"]})   # the idea's pains are always shown

        c = TestClient(create_app(self.s, self.client))
        sid = c.post("/api/sessions").json()["session_id"]
        for text in ("I like personal finance and know Python.",
                     "About 12 hours per week, S$800 budget, I live in NTU hall.",
                     "Flatmates sharing a flat; a web app that splits shared bills.",
                     "We keep arguing about who owes what every month."):
            c.post(f"/api/sessions/{sid}/messages", json={"text": text})
        import time
        tid = c.post(f"/api/sessions/{sid}/validate", json={}).json()["task"]["id"]
        for _ in range(300):
            task = c.get(f"/api/tasks/{tid}").json()
            if task["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        self.assertEqual(task["status"], "done", task)
        page = c.get(f"/api/reports/{task['report_id']}/print")
        self.assertEqual(page.status_code, 200)
        self.assertIn("<h1>Startup Validator report", page.text)
        self.assertIn("<table>", page.text)
        self.assertIn("print()", page.text)
        self.assertNotIn("print()", c.get(f"/api/reports/{task['report_id']}/print?auto=false").text)
        self.assertEqual(c.get("/api/reports/rep_nope/print").status_code, 404)


if __name__ == "__main__":
    unittest.main()
