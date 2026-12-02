"""Web API end to end with a fake OpenAI client and a temp database; no network."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
from sv11.config import Settings
from tests.fakes import FakeOpenAI

ROOT = Path(__file__).resolve().parent.parent
REPORT = json.loads((ROOT / "examples" / "reports" / "web_demo_2026-12-01.json").read_text(encoding="utf-8"))


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = FakeOpenAI(verdicts=("drop", "pivot", "drop"))
        self.s = Settings(db_path=os.path.join(self.tmp.name, "m11.db"), max_report_chars=200_000)
        self.c = TestClient(create_app(self.s, llm_client=self.fake))

    def tearDown(self):
        self.tmp.cleanup()

    def test_health_pages_examples(self):
        h = self.c.get("/api/m11/health").json()
        self.assertEqual((h["prompt_version"], h["model"], h["runs"]), ("m11_v3", "gpt-4.1-mini", 3))
        self.assertIn("M11Advice", self.c.get("/api/m11/static/m11-advice.js").text)
        self.assertIn("/api/m11/static/m11-advice.js", self.c.get("/").text)
        self.assertGreaterEqual(len(self.c.get("/api/m11/examples").json()), 2)

    def test_advice_saved_and_reused(self):
        r = self.c.post("/api/m11/advice", json={"report": REPORT, "report_id": "rep_x"})
        self.assertEqual(r.status_code, 200, r.text)
        a = r.json()
        self.assertEqual((a["verdict"], a["agreement"]["majority"], a["report_id"]), ("drop", 2, "rep_x"))
        self.assertEqual(self.c.get(f"/api/m11/advice/{a['advice_id']}").json(), a)
        again = self.c.post("/api/m11/advice", json={"report": REPORT}).json()
        self.assertEqual(again["advice_id"], a["advice_id"])
        self.assertEqual(len(self.fake.calls), 3)
        refreshed = self.c.post("/api/m11/advice", json={"report": REPORT, "refresh": True}).json()
        self.assertTrue(all(x["cache_hit"] for x in refreshed["runs"]))   # LLM answers stay cached
        self.assertEqual(len(self.fake.calls), 3)
        self.assertEqual(self.c.get("/api/m11/usage").json()[0]["calls"], 6)

    def test_whole_m1_m5_response_is_accepted(self):
        a = self.c.post("/api/m11/advice", json={"report": {"id": "rep_y", "report": REPORT}}).json()
        b = self.c.post("/api/m11/advice", json={"report": REPORT}).json()
        self.assertEqual(a["advice_id"], b["advice_id"])

    def test_errors(self):
        self.assertEqual(self.c.post("/api/m11/advice", json={"report": {"pains": []}}).status_code, 422)
        self.assertEqual(self.c.post("/api/m11/advice", json={"report": REPORT, "extra": 1}).status_code, 422)
        self.assertEqual(self.c.get("/api/m11/advice/adv_missing").status_code, 404)
        big = {**REPORT, "padding": "x" * 200_001}
        self.assertEqual(self.c.post("/api/m11/advice", json={"report": big}).status_code, 413)
        off = TestClient(create_app(Settings(db_path=":memory:", enabled=False), llm_client=self.fake))
        self.assertEqual(off.post("/api/m11/advice", json={"report": REPORT}).status_code, 503)
        broken = TestClient(create_app(Settings(db_path=":memory:"), llm_client=FakeOpenAI(fail=True)))
        self.assertEqual(broken.post("/api/m11/advice", json={"report": REPORT}).status_code, 502)


if __name__ == "__main__":
    unittest.main()
