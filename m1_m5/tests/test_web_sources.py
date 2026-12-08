"""Free web sources for auto-collect (offline): idea type -> source mix, planner choices checked by
code, Stack Exchange API, web search -> fetched pages (Discourse, Trustpilot, generic page).
Search snippets never become evidence; a generic site counts as one author. No network."""
import json
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from sv import m2_collect as col
from sv import m2_web as web
from sv import m5_competitors as m5
from sv.config import Settings
from sv.m1_idea import latest_idea
from sv.m2_autocollect import auto_collect, plan_search
from sv.pipeline import validate
from tests.test_autocollect import PROBLEM, Base, PlanningFake

S = Settings(author_salt="t")

ARTICLE = """<html><head><meta property="article:published_time" content="2026-05-02T10:00:00Z"></head>
<body><nav><p>Home | Pricing | Blog | Sign in to see everything we offer today and more</p></nav>
<article><h1>Our clinic scheduling mess</h1>
<p>Every Monday our front desk spends two hours rebuilding the doctors' rota in a spreadsheet because the booking system cannot handle split shifts.</p>
<p>When a doctor calls in sick we phone every patient by hand; nothing in the tool tells us who is affected or offers them another slot.</p>
<p>short line</p></article>
<footer><p>Copyright 2026 Example Clinic Software. All rights reserved. Terms and privacy.</p></footer></body></html>"""

DISCOURSE_HTML = '<html><head><meta name="generator" content="Discourse 3.2"></head><body>topic</body></html>'
DISCOURSE_JSON = {"id": 42, "slug": "rota-pain", "title": "Rota tools for small clinics?", "post_stream": {"posts": [
    {"id": 1, "post_number": 1, "username": "ann", "created_at": "2026-03-01T00:00:00Z",
     "cooked": "<p>We tried three rota tools and every one breaks when a nurse swaps a shift.</p>"},
    {"id": 2, "post_number": 2, "username": "bob", "created_at": "2026-03-02T00:00:00Z",
     "cooked": "<p>Same here, the swap approval flow takes days and staff just text each other instead.</p>"},
    {"id": 3, "post_number": 3, "username": "cat", "created_at": "2026-03-03T00:00:00Z", "cooked": "<p>+1</p>"}]}}

TRUSTPILOT_HTML = "<html><body><script id=\"__NEXT_DATA__\" type=\"application/json\">" + json.dumps(
    {"props": {"pageProps": {"reviews": [
        {"id": "r1", "rating": 1, "title": "Lost all bookings", "text": "After the update every booking for next week vanished and support never answered.",
         "consumer": {"id": "c1"}, "dates": {"publishedDate": "2026-04-01T00:00:00Z"}},
        {"id": "r2", "rating": 5, "title": "Great", "text": "Works perfectly for our team, very happy with everything so far.",
         "consumer": {"id": "c2"}, "dates": {"publishedDate": "2026-04-02T00:00:00Z"}}]}}}) + "</script></body></html>"

SNIPPET = "SNIPPET TEXT FROM THE SEARCH ENGINE that must never be stored"


def fake_pages(url, delay=1.0):
    if url.endswith("/t/rota-pain/42.json"):
        return json.dumps(DISCOURSE_JSON)
    return {"https://forum.example.org/t/rota-pain/42": DISCOURSE_HTML,
            "https://www.trustpilot.com/review/rota.example": TRUSTPILOT_HTML,
            "https://blog.example.com/clinic-rota": ARTICLE}.get(url)


def fake_search(s, query, n=8):
    return [{"url": u, "title": SNIPPET} for u in (
        "https://forum.example.org/t/rota-pain/42", "https://www.trustpilot.com/review/rota.example",
        "https://blog.example.com/clinic-rota", "https://www.reddit.com/r/medicine/abc",
        "https://files.example.com/guide.pdf", "https://down.example.net/x")][:n]


class Patch(unittest.TestCase):
    def setUp(self):
        self._saved = {"search_web": web.search_web, "fetch_html": web.fetch_html}
        web.search_web, web.fetch_html = fake_search, fake_pages

    def tearDown(self):
        for k, v in self._saved.items():
            setattr(web, k, v)


class PageParsingTest(unittest.TestCase):
    def test_generic_page_is_one_author_and_skips_navigation(self):
        posts = web.parse_generic(S, "https://blog.example.com/clinic-rota", ARTICLE)
        self.assertEqual(len(posts), 1)                     # two paragraphs fit in one block
        p = posts[0]
        self.assertIn("split shifts", p.post_text)
        self.assertIn("phone every patient", p.post_text)
        self.assertNotIn("Pricing", p.post_text)
        self.assertNotIn("Copyright", p.post_text)
        self.assertEqual((p.platform, p.post_date[:10]), ("web", "2026-05-02"))
        long_page = ARTICLE.replace("</article>", "".join(f"<p>{'pain ' * 80} {i}</p>" for i in range(6)) + "</article>")
        many = web.parse_generic(S, "https://blog.example.com/clinic-rota", long_page)
        self.assertGreater(len(many), 1)
        self.assertEqual(len({x.author_id_hash for x in many}), 1)     # the whole site is ONE author

    def test_discourse_posts_keep_their_authors(self):
        posts = web.parse_discourse(S, "https://forum.example.org/t/rota-pain/42", DISCOURSE_JSON)
        self.assertEqual(len(posts), 2)                    # "+1" is too short
        self.assertTrue(posts[0].post_text.startswith("Rota tools for small clinics?"))
        self.assertEqual(len({p.author_id_hash for p in posts}), 2)
        self.assertEqual(posts[1].source_url, "https://forum.example.org/t/rota-pain/42/2")
        self.assertEqual(web._discourse_json_url("https://forum.example.org/t/rota-pain/42/7?u=x"),
                         "https://forum.example.org/t/rota-pain/42.json")

    def test_trustpilot_keeps_low_ratings_only(self):
        posts = web.parse_trustpilot(S, "https://www.trustpilot.com/review/rota.example", TRUSTPILOT_HTML)
        self.assertEqual([p.item_id for p in posts], ["trustpilot_r1"])
        self.assertEqual(posts[0].rating, 1)


class CollectWebTest(Patch):
    def test_search_hits_become_page_posts_never_snippets(self):
        seen = set()
        posts, pages = web.collect_web(S, ["clinic rota problems forum"], 8, 10, seen, delay=0)
        kinds = {p["url"]: p["kind"] for p in pages}
        self.assertEqual(kinds["https://forum.example.org/t/rota-pain/42"], "discourse")
        self.assertEqual(kinds["https://www.trustpilot.com/review/rota.example"], "trustpilot")
        self.assertEqual(kinds["https://blog.example.com/clinic-rota"], "page")
        self.assertEqual(kinds["https://down.example.net/x"], "unreadable")
        self.assertNotIn("https://www.reddit.com/r/medicine/abc", kinds)    # social sites skipped
        self.assertNotIn("https://files.example.com/guide.pdf", kinds)      # files skipped
        self.assertEqual({p.platform for p in posts}, {"forum", "trustpilot", "web"})
        self.assertFalse(any(SNIPPET in p.post_text for p in posts))
        again, pages2 = web.collect_web(S, ["clinic rota problems forum"], 8, 10, seen, delay=0)
        self.assertEqual((again, pages2), ([], []))         # pages already read are not fetched twice

    def test_search_failure_is_recorded(self):
        def boom(s, q, n=8):
            raise ConnectionError("Max retries exceeded")
        web.search_web = boom
        before = len(col.FAILURES)
        posts, pages = web.collect_web(S, ["x"], 5, 5, set(), delay=0)
        self.assertEqual((posts, pages), ([], []))
        self.assertEqual(col.FAILURES[before]["source"], "web")


class FakeResp:
    def __init__(self, status, data):
        self.status_code, self._data, self.headers = status, data, {"content-type": "application/json; charset=utf-8"}

    def json(self):
        return self._data


class StackExchangeTest(unittest.TestCase):
    def setUp(self):
        self._get = web.requests.get

    def tearDown(self):
        web.requests.get = self._get

    def test_questions_become_posts_and_api_errors_are_recorded(self):
        calls = []

        def get(url, params=None, **k):
            calls.append(params)
            if params["site"] == "money":
                return FakeResp(200, {"items": [{"question_id": 7, "title": "Splitting rent fairly",
                                                 "body": "<p>My flatmates and I fight every month about utilities and nobody tracks it.</p>",
                                                 "link": "https://money.stackexchange.com/q/7", "creation_date": 1767225600,
                                                 "owner": {"user_id": 99}}]})
            return FakeResp(400, {"error_id": 400, "error_name": "bad_parameter", "error_message": "site is required"})
        web.requests.get = get
        before = len(col.FAILURES)
        posts = web.collect_stackexchange(replace(S, stackexchange_key="k"), ["split rent"], ["money", "nosuch"], 10)
        self.assertEqual([p.item_id for p in posts], ["se_money_7"])
        self.assertEqual((posts[0].platform, posts[0].post_date[:4]), ("stackexchange", "2026"))
        self.assertEqual(calls[0]["key"], "k")
        self.assertIn("bad_parameter", col.FAILURES[before]["error"])


class B2BPlanner(PlanningFake):
    """Plans a B2B idea and tries to sneak in an invalid type, site and subreddit names."""

    def __init__(self, idea_type="b2b"):
        super().__init__()
        self.idea_type = idea_type

    def route(self, system, user):
        if system.startswith("You decide WHERE to look for public complaints"):
            self.plans.append(user)
            return {"domain": "clinic staff scheduling", "hn_queries": ["clinic scheduling software"],
                    "app_search_terms": ["staff rota"], "app_category": "Medical", "idea_type": self.idea_type,
                    "subreddits": ["r/medicine", "not a sub!", "Nursing", "medicine"],
                    "stackexchange_sites": ["workplace", "made-up-site", "WORKPLACE"],
                    "web_queries": [f"clinic rota software complaints {len(self.plans)}"]}
        return super().route(system, user)


class PlannerCheckTest(Base):
    def test_code_validates_the_planners_choices(self):
        self.client = B2BPlanner(idea_type="rocket-ship")
        self.llm = type(self.llm)(self.s, self.db, self.client)
        plan = plan_search(self.llm, {"problem": "x"}, [], 1)
        self.assertEqual(plan["idea_type"], "app")                 # unknown type -> default
        self.assertEqual(plan["subreddits"], ["medicine", "Nursing"])
        self.assertEqual(plan["stackexchange_sites"], ["workplace"])
        self.assertIn("STACK EXCHANGE SITES: stackoverflow", self.client.plans[0])


class SourceMixTest(Base, Patch):
    def setUp(self):
        Base.setUp(self)
        Patch.setUp(self)
        self.s = replace(self.s, autocollect_web_delay=0, autocollect_max_rounds=1)
        self.client = B2BPlanner()
        self.llm = type(self.llm)(self.s, self.db, self.client)
        self.se_calls = []
        self._se = web.collect_stackexchange
        web.collect_stackexchange = lambda s, qs, sites, per_query=30: self.se_calls.append(sites) or []

        def no_store(q, n=3):
            raise AssertionError("app stores are not searched for a B2B idea")
        m5.store_search = no_store

    def tearDown(self):
        web.collect_stackexchange = self._se
        Patch.tearDown(self)
        Base.tearDown(self)

    def test_b2b_idea_uses_web_and_stack_exchange_not_app_stores(self):
        self.profile_and_idea(problem="Small clinics rebuild staff rotas by hand every week")
        res = auto_collect(self.llm, self.db, self.s, latest_idea(self.db), "database empty")
        self.assertEqual(res["idea_type"], "b2b")
        self.assertEqual(set(res["sources"]), {"hackernews", "stackexchange", "web"})   # no stores, no Reddit key
        self.assertEqual(self.se_calls, [["workplace"]])
        self.assertEqual(res["sources"]["web"]["found"], 4)       # 2 forum posts, 1 review, 1 page block
        self.assertEqual(res["apps"], [])
        self.assertIn("reddit", res["skipped"])
        self.assertTrue(any("reddit.com/prefs/apps" in m for m in res["messages"]))
        self.assertEqual(sum(1 for pg in res["pages"] if pg["posts"]), 3)
        rows = self.db.query("SELECT platform, COUNT(*) n FROM raw_posts GROUP BY platform")
        self.assertEqual({r["platform"]: r["n"] for r in rows if r["platform"] in ("forum", "trustpilot", "web")},
                         {"forum": 2, "trustpilot": 1, "web": 1})

    def test_reddit_runs_when_a_key_is_set(self):
        got = []
        saved = col.collect_reddit
        col.collect_reddit = lambda s, qs, subs, per_query=50: got.append(subs) or []
        try:
            self.s = replace(self.s, reddit_client_id="id", reddit_client_secret="secret")
            self.profile_and_idea(problem="Small clinics rebuild staff rotas by hand every week")
            res = auto_collect(self.llm, self.db, self.s, latest_idea(self.db), "database empty")
        finally:
            col.collect_reddit = saved
        self.assertEqual(got, [["medicine", "Nursing"]])
        self.assertIn("reddit", res["sources"])
        self.assertEqual(res["skipped"], {})

    def test_reddit_archive_runs_without_a_key(self):
        got = []
        saved = col.collect_reddit
        col.collect_reddit = lambda s, qs, subs, per_query=50: got.append(subs) or []
        try:
            self.s = replace(self.s, reddit_archive=True)
            self.profile_and_idea(problem="Small clinics rebuild staff rotas by hand every week")
            res = auto_collect(self.llm, self.db, self.s, latest_idea(self.db), "database empty")
        finally:
            col.collect_reddit = saved
        self.assertEqual(got, [["medicine", "Nursing"]])
        self.assertIn("reddit", res["sources"])
        self.assertNotIn("reddit", res["skipped"])

    def test_report_states_idea_type_and_pages_read(self):
        m5.store_search = lambda q, n=3: []          # M5 (competitors) may still look at the stores
        self.profile_and_idea(problem="Small clinics rebuild staff rotas by hand every week")
        out = validate(self.llm, self.emb, self.db, self.s, auto_collect=True)
        self.assertTrue(out["ok"], out)
        md = Path(out["stages"][-1]["result"]["path"]).read_text(encoding="utf-8")
        self.assertIn("Idea type", md)
        self.assertIn("`b2b`", md)
        self.assertIn("search snippets are never used as evidence", md)
        self.assertIn("Web pages read", md)
        self.assertIn("forum.example.org", md)




class CollectFixesTest(unittest.TestCase):
    """Holdout-run fixes: dead Stack Exchange sites, the free-search circuit breaker, gap output length."""

    def test_dead_stackexchange_site_is_asked_once(self):
        from sv import m2_web as w
        calls = []

        def get(url, params=None, headers=None, timeout=None):
            calls.append(params["site"])
            return SimpleNamespace(status_code=400, headers={"content-type": "application/json"},
                                   json=lambda: {"error_id": 400, "error_name": "bad_parameter",
                                                 "error_message": "No site found for name `nosuchsite`"})
        old = w.requests.get
        w.requests.get = get
        try:
            w._DEAD_SE_SITES.discard("nosuchsite")
            self.assertEqual(w.collect_stackexchange(Settings(db_path=":memory:"), ["a", "b", "c"], ["nosuchsite"]), [])
        finally:
            w.requests.get = old
            w._DEAD_SE_SITES.discard("nosuchsite")
        self.assertEqual(calls, ["nosuchsite"])
        self.assertNotIn("productivity", w.SE_SITES)

    def test_engine_that_keeps_timing_out_is_left_out(self):
        import logging
        from sv import m2_web as w
        w._engine_off.clear(); w._engine_strikes.clear()
        lg = logging.getLogger("ddgs.ddgs")
        try:
            for _ in range(w.ENGINE_STRIKES - 1):
                lg.info("Error in engine %s: %r", "duckduckgo", TimeoutError("operation timed out"))
            lg.info("Error in engine %s: %r", "yahoo", ValueError("No results found."))   # not a strike
            self.assertIn("duckduckgo", w.ddg_backends())
            lg.info("Error in engine %s: %r", "duckduckgo", TimeoutError("operation timed out"))
            self.assertNotIn("duckduckgo", w.ddg_backends().split(","))
            self.assertIn("yahoo", w.ddg_backends())
        finally:
            w._engine_off.clear(); w._engine_strikes.clear()

    def test_gap_analysis_asks_for_a_longer_answer(self):
        from sv import m5_competitors as m5
        seen = {}

        class L:
            def json(self, schema, system, user, **kw):
                seen.update(kw)
                return schema(gaps=[])
        m5.find_gaps(L(), "pain", {"r1": {"text": "bad app", "competitor": "X", "url": "u"}})
        self.assertEqual(seen["max_tokens"], 4096)


if __name__ == "__main__":
    unittest.main()
