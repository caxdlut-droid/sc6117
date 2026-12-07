"""Free web search (offline): only general web engines, searches spaced out, failed or empty
searches retried, the same query reused for 24 h (M2 and M5 share it), Tavily falling back to the
free engines. The ddgs client and Tavily are fakes."""
import sys
import types
import unittest

from sv import m2_web as web
from sv import m5_competitors as m5


class FakeDDGS:
    calls: list = []
    answers: list = []          # one entry per call: list of hits, or an Exception

    def __init__(self, timeout=None):
        pass

    def text(self, query, max_results=8, backend="auto"):
        FakeDDGS.calls.append((query, backend))
        a = FakeDDGS.answers.pop(0) if FakeDDGS.answers else [{"href": "https://forum.example/t/1", "title": "t"}]
        if isinstance(a, Exception):
            raise a
        return a


class SearchTest(unittest.TestCase):
    def setUp(self):
        self._saved = (web.SEARCH_GAP, web.SEARCH_RETRIES, web._tavily, sys.modules.get("ddgs"))
        web.SEARCH_GAP, web.SEARCH_RETRIES = 0.0, (0.0, 0.0)
        web._cache.clear()
        FakeDDGS.calls, FakeDDGS.answers = [], []
        sys.modules["ddgs"] = types.SimpleNamespace(DDGS=FakeDDGS)

    def tearDown(self):
        web.SEARCH_GAP, web.SEARCH_RETRIES, web._tavily, ddgs = self._saved
        if ddgs is None:
            sys.modules.pop("ddgs", None)
        else:
            sys.modules["ddgs"] = ddgs
        web._cache.clear()

    def test_only_general_web_engines(self):
        web.search_query("split bills forum", 5)
        backend = FakeDDGS.calls[0][1]
        self.assertNotIn("wikipedia", backend)
        self.assertNotIn("grokipedia", backend)
        self.assertIn("duckduckgo", backend)

    def test_throttled_or_empty_searches_are_retried(self):
        FakeDDGS.answers = [RuntimeError("429 ratelimit"), [], [{"href": "https://a.example/x", "title": "x"}]]
        hits = web.search_query("split rent", 5)
        self.assertEqual([h["url"] for h in hits], ["https://a.example/x"])
        self.assertEqual(len(FakeDDGS.calls), 3)

    def test_gives_up_after_three_attempts_with_the_reason(self):
        FakeDDGS.answers = [RuntimeError("429"), RuntimeError("429"), RuntimeError("429 ratelimit")]
        with self.assertRaisesRegex(RuntimeError, "ratelimit"):
            web.search_query("split rent", 5)
        self.assertEqual(len(FakeDDGS.calls), 3)

    def test_same_query_is_reused_by_m2_and_m5(self):
        web.search_query("Splitwise alternative", 5)
        out = m5.web_search("splitwise alternative ", 5)            # M5, same words
        self.assertEqual(out[0]["href"], "https://forum.example/t/1")
        self.assertEqual(len(FakeDDGS.calls), 1)

    def test_tavily_failure_falls_back_to_free_search(self):
        def broken(key, q, n):
            raise RuntimeError("432 quota exceeded")
        web._tavily = broken
        hits = web.search_query("split rent", 5, tavily_key="k")
        self.assertEqual(hits[0]["url"], "https://forum.example/t/1")
        web._tavily = lambda key, q, n: [{"url": "https://t.example/1", "title": "t"}]
        self.assertEqual(web.search_query("other words", 5, tavily_key="k")[0]["url"], "https://t.example/1")


if __name__ == "__main__":
    unittest.main()


class AdLinkTest(unittest.TestCase):
    def test_sponsored_redirects_are_dropped(self):
        from sv.m2_web import DDG_BACKENDS, is_ad_link
        self.assertNotIn("bing", DDG_BACKENDS.split(","))
        self.assertTrue(is_ad_link("https://www.bing.com/aclick?ld=e8pc&u=aHR0cHM"))
        self.assertTrue(is_ad_link("https://example.com/landing?utm_source=bing&msclkid=d10"))
        self.assertTrue(is_ad_link("https://www.googleadservices.com/pagead/aclk?sa=L"))
        self.assertFalse(is_ad_link("https://www.experian.com/blogs/ask-experian/how-to-split-bills"))
