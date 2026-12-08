"""Evaluation harness (offline): baseline checks against fake pages, metrics, failure cases,
blinded labels and resume."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from sv import eval_run as ev
from sv.config import Settings

PAGES = {"https://forum.example/t/1": "I chase every client for weeks. Late invoices kill my cash flow.",
         "https://tool.example/pricing": "Pro plan S$15 per month"}


def fake_fetch(url):
    if url in PAGES:
        return "ok", PAGES[url]
    return ("robots_blocked", "") if "reddit" in url else ("not_found", "")


class BaselineClient:
    def __init__(self):
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.calls += 1
        out = {"pains": [
            {"pain": "late payment", "quote": "Late invoices kill my cash flow.", "source_url": "https://forum.example/t/1"},
            {"pain": "invented", "quote": "Nobody said this.", "source_url": "https://forum.example/t/1"},
            {"pain": "dead link", "quote": "x", "source_url": "https://gone.example/a"},
            {"pain": "app review", "quote": "y", "source_url": "https://play.google.com/store/apps/details?id=a"}],
            "competitors": [{"name": "Tool", "price": "S$15/month", "url": "https://tool.example/pricing"},
                            {"name": "Other", "price": "$99/year", "url": "https://tool.example/pricing"}],
            "verdict": "proceed", "confidence": "medium", "reasons": ["r"]}
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(out)))],
                               usage=SimpleNamespace(prompt_tokens=100, completion_tokens=50))


def fake_report():
    ev_rows = [{"quote": "Late invoices kill my cash flow.", "source_url": "https://forum.example/t/1",
                "platform": "web"},
               {"quote": "great", "source_url": "https://apps.apple.com/sg/app/id1", "platform": "appstore"}]
    return {"traceability": {"raw_posts": 120, "pain_claims": 40, "unsupported_quotes": 3, "m4_citation_resets": 1},
            "evidence_coverage": {"sources": {"web": {"found": 50}, "stackexchange": {"found": 0}}},
            "idea_check": {"verdict": "weak_evidence", "matched_authors": 2},
            "pains": [{"fit": {"canonical_pain": "clients pay late"},
                       "score": {"n_authors": 6, "n_platforms": 1, "evidence": ev_rows},
                       "competitors": [{"price": "S$15/month", "pricing_quote": "S$15 per month"},
                                       {"price": "unknown (quoted price not found on page)", "pricing_quote": ""}]}],
            "product_complaints": [{"canonical_pain": "app crashes"}]}


def fake_system(s, idea, profile, folder):
    (folder / "report.json").write_text(json.dumps(fake_report()), encoding="utf-8")
    fake_system.calls += 1
    return {"ok": True, "seconds": 660, "stages": [{"stage": "collect", "ok": True, "seconds": 300}],
            "tokens": {"prompt": 1_000_000, "completion": 100_000},
            "m11": {"verdict": "drop", "confidence": "medium", "agreement": {"runs": 3, "majority": 2, "votes": {"drop": 2, "pivot": 1},
                                                              "has_majority": True}, "reasons": [{"claim": "few authors", "evidence_ids": ["E1"]}],
                    "tokens": {"prompt": 0, "completion": 0}},
            "m7": {"recommended": "subscription"}}


class CheckLinkTest(unittest.TestCase):
    def test_statuses(self):
        self.assertEqual(ev.check_link("https://forum.example/t/1", quote="late invoices KILL my cash flow.",
                                       fetch=fake_fetch), "verified")
        self.assertEqual(ev.check_link("https://forum.example/t/1", quote="made up", fetch=fake_fetch),
                         "quote_not_found")
        self.assertEqual(ev.check_link("https://gone.example/a", quote="x", fetch=fake_fetch), "not_found")
        self.assertEqual(ev.check_link("https://www.reddit.com/r/x/comments/abcdef/", quote="x", fetch=fake_fetch),
                         "robots_blocked")
        self.assertEqual(ev.check_link("https://play.google.com/x", quote="x", fetch=fake_fetch), "not_checkable")
        self.assertEqual(ev.check_link("n/a", quote="x", fetch=fake_fetch), "no_url")
        self.assertEqual(ev.check_link("https://tool.example/pricing", price="S$15/month", fetch=fake_fetch),
                         "verified")
        self.assertEqual(ev.check_link("https://tool.example/pricing", price="$99", fetch=fake_fetch),
                         "price_not_found")


class RedditLookupTest(unittest.TestCase):
    ROWS = {"1yfbo78": {"id": "1yfbo78", "subreddit": "roommates", "title": "Missed payment",
                        "selftext": "My roommates are kicking me out over one late rent payment."},
            "9x8v9k": {"id": "9x8v9k", "subreddit": "de", "title": "AfD news", "selftext": ""},
            "c1": {"id": "c1", "subreddit": "roommates", "body": "We split every bill evenly."}}

    def setUp(self):
        import requests
        self._get, self._sleep = requests.get, ev.time.sleep
        ev.time.sleep = lambda x: None

        def get(url, params=None, timeout=None):
            rid = params["ids"]
            data = [self.ROWS[rid]] if rid in self.ROWS else []
            return SimpleNamespace(status_code=200, json=lambda: {"data": data})
        requests.get = get

    def tearDown(self):
        import requests
        requests.get, ev.time.sleep = self._get, self._sleep

    def test_reddit_links_checked_through_the_archive(self):
        u = "https://www.reddit.com/r/roommates/comments/1yfbo78/missed/"
        self.assertEqual(ev.check_link(u, quote="kicking me out over one late rent payment"), "verified")
        self.assertEqual(ev.check_link(u, quote="a sentence nobody wrote"), "quote_not_found")
        self.assertEqual(ev.check_link("https://www.reddit.com/r/remote/comments/9x8v9k/how_do_you/", quote="x"),
                         "wrong_post")
        self.assertEqual(ev.check_link("https://reddit.com/r/remote/comments/zzzzzz/x/", quote="x"), "not_found")
        self.assertEqual(ev.check_link("https://www.reddit.com/r/Roommates/comments/1yfbo78/x/c1/",
                                       quote="split every bill evenly"), "verified")
        self.assertIsNone(ev._reddit_lookup("https://www.reddit.com/r/roommates/"))


class HackerNewsLookupTest(unittest.TestCase):
    ITEMS = {"34646231": {"id": 34646231, "type": "comment",
                          "text": "Our API docs drift from the real endpoints every <i>sprint</i>.<p>Support hates it."},
             "11": {"id": 11, "deleted": True}}

    def setUp(self):
        import requests
        self._get, self._sleep = requests.get, ev.time.sleep
        ev.time.sleep = lambda x: None

        def get(url, timeout=None):
            item_id = url.rsplit("/", 1)[1].removesuffix(".json")
            return SimpleNamespace(status_code=200, json=lambda: self.ITEMS.get(item_id))
        requests.get = get

    def tearDown(self):
        import requests
        requests.get, ev.time.sleep = self._get, self._sleep

    def test_hn_links_checked_through_the_item_api(self):
        u = "https://news.ycombinator.com/item?id=34646231"
        self.assertEqual(ev.check_link(u, quote="Our API docs drift from the real endpoints"), "verified")
        self.assertEqual(ev.check_link(u, quote="nobody said this"), "quote_not_found")
        self.assertEqual(ev.check_link("https://news.ycombinator.com/item?id=11", quote="x"), "not_found")
        self.assertEqual(ev.check_link("https://news.ycombinator.com/item?id=999", quote="x"), "not_found")
        self.assertIsNone(ev._hn_lookup("https://news.ycombinator.com/news"))


class EvalRunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.ideas = root / "ideas.json"
        self.ideas.write_text(json.dumps({"profile": {"budget_sgd": 800}, "ideas": [
            {"id": "a", "target_customer": "t", "problem": "p", "solution": "s", "acceptable": ["proceed", "pivot"]},
            {"id": "b", "target_customer": "t", "problem": "p", "solution": "s", "acceptable": ["drop"]}]}))
        self.out = root / "run"
        self.client = BaselineClient()
        fake_system.calls = 0

    def tearDown(self):
        self.tmp.cleanup()

    def run_eval(self, **kw):
        def base(llm, idea, prof, fetch=None):
            llm._client = self.client
            return ev.run_baseline(llm, idea, prof, fetch=fetch)
        return ev.run_eval(Settings(db_path=":memory:"), str(self.ideas), str(self.out), system_fn=fake_system,
                           baseline_fn=base, fetch=fake_fetch, log=lambda *_: None, **kw)

    def test_metrics_and_files(self):
        res = self.run_eval()
        a = res["rows"][0]
        self.assertEqual(a["minutes"], 11.0)
        self.assertEqual(a["live_quote_verified"], 1.0)          # app-store link excluded, forum quote found
        self.assertEqual(a["live_quote_checked"], 1)
        self.assertEqual(a["base_quote_verified"], 0.333)        # 1 of 3 checkable (play store excluded)
        self.assertEqual(a["base_price_verified"], 0.5)
        self.assertEqual((a["prices_shown"], a["prices_quoted_verbatim"]), (2, 1))
        self.assertFalse(a["m11_in_acceptable"])
        self.assertEqual(a["m11_agreement"], 0.67)
        self.assertTrue(res["rows"][1]["m11_in_acceptable"])
        self.assertTrue(a["base_in_acceptable"])
        self.assertEqual(a["system_usd"], 0.56)                  # 1M in * 0.40 + 0.1M out * 1.60
        for name in ("summary.csv", "summary.md", "failures.md", "labels.csv", "labels_key.json"):
            self.assertTrue((self.out / name).exists(), name)
        md = (self.out / "summary.md").read_text(encoding="utf-8")
        self.assertIn("| baseline quotes | 2/6 (33%) | 2/4 (50%) |", md)     # 2 ideas pooled
        self.assertIn("- M11: drop 2", md)
        kinds = {f["kind"] for f in res["failures"]}
        self.assertTrue({"source_coverage", "weak_evidence", "single_platform", "citation_reset", "price_unverified",
                         "verdict_disagreement", "verdict_instability", "slow", "baseline_hallucination",
                         "baseline_price"} <= kinds)
        self.assertGreaterEqual(len(res["failures"]), 10)

    def test_recheck_needs_no_model_call(self):
        self.run_eval()
        PAGES["https://gone.example/a"] = "x"                     # the page is back
        try:
            res = self.run_eval(recheck=True)
        finally:
            del PAGES["https://gone.example/a"]
        self.assertEqual((fake_system.calls, self.client.calls), (2, 2))
        self.assertIn("verified:2", res["rows"][0]["base_quote_status"])

    def test_m11_only_compares_before_and_after(self):
        self.run_eval()
        new = {"verdict": "pivot", "converter": "1.3",
               "agreement": {"runs": 3, "majority": 3, "votes": {"pivot": 3}, "has_majority": True}}
        md = ev.rerun_m11(str(self.ideas), str(self.out), m11_fn=lambda rep, rid: new, log=lambda *_: None)
        self.assertIn("| a | proceed/pivot | drop | drop 2, pivot 1 | pivot | pivot 3 |", md)
        self.assertIn("- within expected, before: 1/2", md)
        self.assertIn("- within expected, after: 1/2", md)
        self.assertIn("- verdicts after: pivot 2", md)
        self.assertTrue((self.out / "a" / "m11_rerun.json").exists())
        self.assertTrue((self.out / "a" / "m11_rerun_1.3.json").exists())
        self.assertTrue((self.out / "m11_rerun_1.3.md").exists())
        self.assertEqual(fake_system.calls, 2)                    # nothing else ran again

    def test_m11_only_keeps_prompt_versions_apart(self):
        self.run_eval()
        new = {"verdict": "proceed", "converter": "1.4", "prompt": "m11_v4",
               "agreement": {"runs": 3, "majority": 3, "votes": {"proceed": 3}, "has_majority": True}}
        md = ev.rerun_m11(str(self.ideas), str(self.out), m11_fn=lambda rep, rid: new, log=lambda *_: None)
        self.assertTrue((self.out / "a" / "m11_rerun_v4-1.4.json").exists())
        self.assertTrue((self.out / "m11_rerun_v4-1.4.md").exists())
        self.assertIn("- separation, before: not drop 0/1 where proceed was acceptable vs 0/1", md)
        self.assertIn("- separation, after: not drop 1/1 where proceed was acceptable vs 1/1", md)

    def test_separation(self):
        good, weak = {"acceptable": ["proceed", "pivot"]}, {"acceptable": ["pivot", "drop"]}
        sep = ev.separation([(good, {"verdict": "proceed"}), (good, {"verdict": "drop"}),
                             (weak, {"verdict": "drop"}), (weak, {"verdict": "pivot"}), (weak, {"error": "x"})])
        self.assertEqual(sep, {"good": (1, 2), "weak": (1, 2), "proceed_good": 1, "proceed_weak": 0})
        self.assertEqual(ev.m11_version({"converter": "1.4"}), "1.4")
        self.assertEqual(ev.m11_version({"converter": "1.4", "prompt": "m11_v4"}), "v4-1.4")

    def test_resume_skips_finished_ideas(self):
        self.run_eval()
        self.run_eval()
        self.assertEqual(fake_system.calls, 2)
        self.assertEqual(self.client.calls, 2)
        self.run_eval(summary_only=True)
        self.assertEqual(fake_system.calls, 2)

    def test_labels_are_blinded_and_kept(self):
        self.run_eval()
        with open(self.out / "labels.csv", newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual({r["list"] for r in rows}, {"A", "B"})
        self.assertNotIn("system", rows[0])
        for r in rows:
            r["relevant"] = "1" if r["pain"] in ("clients pay late", "late payment") else "0"
        with open(self.out / "labels.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        self.run_eval(summary_only=True)                          # rebuilding keeps the labels
        sc = ev.label_scores(self.out)
        self.assertEqual(sc["S"], {"n": 2, "precision": 1.0})
        self.assertEqual(sc["B"], {"n": 8, "precision": 0.25})


if __name__ == "__main__":
    unittest.main()
