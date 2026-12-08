"""M6 / M7 through the agent's API (offline): the buttons on a report call ../m6_m7 with the
report's competitors and payment signals; web search and page fetches are fakes."""
import time

from fastapi.testclient import TestClient

from app import create_app
from sv import m2_web as web
from sv.m2_collect import save_posts
from tests.test_autocollect import Base, PlanningFake
from tests.test_pipeline import posts

PAGE = "<html><body><nav>menu</nav><p>Singapore had 1,397,700 resident households in 2023.</p></body></html>"


class M67Fake(PlanningFake):
    def __init__(self):
        super().__init__()
        self.m67 = []

    def route(self, system, user):
        if system.startswith("You compare business models"):
            self.m67.append("m7")
            return {"models": [{"model": "subscription", "fit": "strong", "reason": "flatmates pay monthly", "evidence": []}],
                    "recommended": "subscription", "price": 3, "price_period": "month", "price_rationale": "low",
                    "assumptions": []}
        if system.startswith("You plan a market-size estimate"):
            self.m67.append("m6_plan")
            return {"geography": "Singapore", "customer_unit": "household",
                    "unit_count": {"name": "resident households", "query": "resident households Singapore"},
                    "world_bank_indicators": [], "sam_filters": [], "topdown": [],
                    "assumptions": [{"name": "som_share", "value": 0.01, "unit": "share", "rationale": "first years"}]}
        if system.startswith("You read ONE web page"):
            self.m67.append("m6_extract")
            ok = "1,397,700" in user
            return {"found": ok, "value_text": "1,397,700" if ok else "", "year": "2023",
                    "quote": "Singapore had 1,397,700 resident households in 2023." if ok else ""}
        return super().route(system, user)


class M67ApiTest(Base):
    def setUp(self):
        super().setUp()
        self.client = M67Fake()
        self._web = (web.search_web, web.fetch_html)
        web.search_web = lambda s, q, n=8: [{"url": "https://www.singstat.gov.sg/hh", "title": "SingStat"}]
        web.fetch_html = lambda url, delay=1.0: PAGE
        save_posts(self.db, posts())

    def tearDown(self):
        web.search_web, web.fetch_html = self._web
        super().tearDown()

    def report(self, c):
        sid = c.post("/api/sessions").json()["session_id"]
        for text in ("I like personal finance and know Python.",
                     "About 12 hours per week, S$800 budget, I live in NTU hall.",
                     "Flatmates sharing a flat; a web app that splits shared bills.",
                     "We keep arguing about who owes what every month."):
            c.post(f"/api/sessions/{sid}/messages", json={"text": text})
        return self.wait(c, c.post(f"/api/sessions/{sid}/validate", json={}).json()["task"]["id"])["report_id"]

    def wait(self, c, tid):
        for _ in range(300):
            task = c.get(f"/api/tasks/{tid}").json()
            if task["status"] in ("done", "failed"):
                self.assertEqual(task["status"], "done", task)
                return task
            time.sleep(0.05)
        self.fail("task did not finish")

    def test_business_model_then_market_size(self):
        c = TestClient(create_app(self.s, self.client))
        rid = self.report(c)
        m7 = c.post(f"/api/reports/{rid}/business-model").json()
        self.assertEqual(m7["recommended"], "subscription")
        self.assertEqual(len(m7["models"]), 4)                      # missing models filled in by code
        self.assertIn("<table>", m7["html"])
        c.post(f"/api/reports/{rid}/business-model")                # cached: no second model call
        self.assertEqual(self.client.m67.count("m7"), 1)

        self.assertEqual(c.get(f"/api/reports/{rid}/market-size").status_code, 404)
        st = c.post(f"/api/reports/{rid}/market-size").json()
        self.assertFalse(st["cached"])
        self.wait(c, st["task"]["id"])
        m6 = c.get(f"/api/reports/{rid}/market-size").json()
        self.assertEqual(m6["units"]["value"], 1_397_700)
        self.assertEqual(m6["units"]["source_url"], "https://www.singstat.gov.sg/hh")
        self.assertIsNotNone(m6["tam"])
        self.assertIn("singstat.gov.sg", m6["html"])
        self.assertTrue(c.post(f"/api/reports/{rid}/market-size").json()["cached"])
        self.assertEqual(c.post("/api/reports/rep_nope/business-model").status_code, 404)
        self.assertEqual(c.post("/api/reports/rep_nope/market-size").status_code, 404)

    def test_html_in_figures_is_escaped(self):
        c = TestClient(create_app(self.s, self.client))
        rid = self.report(c)
        c.post(f"/api/reports/{rid}/business-model")
        out = self.db.get_json("meta", "key", f"m7:{rid}")
        out["markdown"] += "\n<script>alert(1)</script>\n"
        self.db.put_json("meta", "key", f"m7:{rid}", out)
        self.assertNotIn("<script>", c.post(f"/api/reports/{rid}/business-model").json()["html"])
