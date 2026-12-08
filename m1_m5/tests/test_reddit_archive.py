"""Reddit without a key (offline): the Arctic Shift archive collector, its fallbacks and wiring."""
import time
import unittest
from dataclasses import replace
from types import SimpleNamespace

from sv import m2_collect as col
from sv.config import Settings

NOW = int(time.time())
POSTS = [{"id": "abc1", "title": "Splitting rent with flatmates is a nightmare",
          "selftext": "Every month we argue about who paid the electricity bill and nobody keeps track.",
          "author": "u1", "created_utc": NOW - 86400, "permalink": "/r/roommates/comments/abc1/splitting/"},
         {"id": "abc2", "title": "short", "selftext": "[removed]", "author": "u2", "created_utc": NOW},
         {"id": "abc3", "title": "Who pays for groceries in a shared flat?", "selftext": "[deleted]",
          "author": "[deleted]", "created_utc": NOW - 100}]
COMMENTS = [{"id": "c9", "link_id": "t3_abc1", "author": "u3", "created_utc": NOW - 50,
             "body": "We use a shared spreadsheet but someone always forgets to update it, so we fight anyway."}]


class FakeGet:
    """Arctic Shift and PullPush. busy=True: Arctic Shift always answers its 'slow down' error."""
    def __init__(self, fail_first=False, error=None, busy=False):
        self.calls, self.fail_first, self.error, self.busy = [], fail_first, error, busy

    def __call__(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, dict(params or {})))
        arctic = "arctic-shift" in url
        if (self.fail_first and len(self.calls) == 1) or (self.busy and arctic):
            return SimpleNamespace(status_code=422, json=lambda: {"data": None, "error": "Timeout. Maybe slow down a bit"})
        if self.error:
            return SimpleNamespace(status_code=200, json=lambda: {"error": self.error})
        posts = url.endswith(("/posts/search", "/submission/"))
        return SimpleNamespace(status_code=200, json=lambda: {"data": POSTS if posts else COMMENTS})


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self._get, self._sleep = col.requests.get, col.time.sleep
        col.time.sleep = lambda x: None
        col._ARCHIVE_PAUSED.clear()
        self.s = Settings(db_path=":memory:", reddit_archive=True)

    def tearDown(self):
        col.requests.get, col.time.sleep = self._get, self._sleep

    def test_posts_and_comments(self):
        col.requests.get = fake = FakeGet()
        posts = col.collect_reddit(self.s, ["split rent"], ["roommates"], per_query=10)
        ids = [p.item_id for p in posts]
        self.assertEqual(ids, ["reddit_t3_abc1", "reddit_t3_abc3", "reddit_t1_c9"])   # short / removed dropped
        p = posts[0]
        self.assertEqual(p.platform, "reddit")
        self.assertEqual(p.source_url, "https://www.reddit.com/r/roommates/comments/abc1/splitting/")
        self.assertTrue(p.post_text.startswith("Splitting rent with flatmates is a nightmare\nEvery month"))
        self.assertTrue(p.post_date.startswith(time.strftime("%Y", time.gmtime(NOW - 86400))))
        self.assertEqual(posts[1].post_text, "Who pays for groceries in a shared flat?")   # body deleted
        self.assertEqual(posts[2].source_url, "https://www.reddit.com/r/roommates/comments/abc1/_/c9/")
        self.assertNotEqual(posts[0].author_id_hash, posts[2].author_id_hash)
        (u1, q1), (u2, q2) = fake.calls
        self.assertTrue(u1.endswith("/api/posts/search") and q1["query"] == "split rent" and q1["subreddit"] == "roommates")
        self.assertTrue(u2.endswith("/api/comments/search") and q2["body"] == "split rent")
        self.assertLess(q1["after"], NOW - 2 * 365 * 86400)          # last 3 years only

    def test_throttled_request_is_retried(self):
        col.requests.get = fake = FakeGet(fail_first=True)
        posts = col.collect_reddit(self.s, ["split rent"], ["roommates"])
        self.assertEqual(len(fake.calls), 3)
        self.assertEqual(len(posts), 3)

    def test_service_error_is_recorded_not_raised(self):
        col.requests.get = FakeGet(error="Timeout. Maybe slow down a bit")
        before = len(col.FAILURES)
        self.assertEqual(col.collect_reddit(self.s, ["split rent"], ["roommates"]), [])
        errs = col.FAILURES[before:]
        self.assertEqual(len(errs), 2)
        self.assertIn("Arctic Shift", errs[0]["error"])
        self.assertIn("PullPush", errs[0]["error"])

    def test_429_pauses_both_archives_and_stops_the_batch(self):
        def get(url, params=None, headers=None, timeout=None):
            get.calls += 1
            return SimpleNamespace(status_code=429, json=lambda: {"error": "Too many requests"})
        get.calls = 0
        col.requests.get = get
        before = len(col.FAILURES)
        self.assertEqual(col.collect_reddit(self.s, ["a", "b", "c"], ["x", "y"]), [])
        self.assertEqual(get.calls, 2)                         # one ask each, no retry after a 429
        self.assertIn("stopped: both Reddit archives answered 429", col.FAILURES[-1]["error"])
        self.assertEqual(len(col.FAILURES) - before, 1)
        get.calls = 0
        self.assertEqual(col.collect_reddit(self.s, ["a"], ["x"]), [])   # still paused: nothing asked
        self.assertEqual(get.calls, 0)

    def test_repeated_failures_stop_the_batch(self):
        col.requests.get = fake = FakeGet(error="Timeout. Maybe slow down a bit")
        before = len(col.FAILURES)
        col.collect_reddit(self.s, ["a", "b", "c", "d"], ["x"])
        errs = col.FAILURES[before:]
        self.assertEqual(len(errs), 4)                          # 3 failed searches + the stop note
        self.assertIn("3 archive searches failed in a row; 5 of 8", errs[-1]["error"])
        self.assertEqual(len(fake.calls), 3 * 3)               # Arctic Shift twice + PullPush, 3 times

    def test_busy_arctic_shift_falls_back_to_pullpush(self):
        col.requests.get = fake = FakeGet(busy=True)
        posts = col.collect_reddit(self.s, ["split rent"], ["roommates"])
        self.assertEqual([p.item_id for p in posts], ["reddit_t3_abc1", "reddit_t3_abc3", "reddit_t1_c9"])
        self.assertTrue(all(p.query.endswith("(pullpush)") for p in posts))
        pp = [(u, q) for u, q in fake.calls if "pullpush" in u]
        self.assertEqual([u.rsplit("/", 2)[-2] for u, _ in pp], ["submission", "comment"])
        self.assertEqual(pp[0][1]["q"], "split rent")
        self.assertEqual(len(fake.calls), 6)                      # 2 Arctic Shift tries + PullPush, twice

    def test_time_budget_stops_further_searches(self):
        col.requests.get = fake = FakeGet()
        s = replace(self.s, reddit_archive_budget=0)
        clock = iter(range(0, 1000, 10))
        saved = col.time.time
        col.time.time = lambda: next(clock)
        try:
            before = len(col.FAILURES)
            posts = col.collect_reddit(s, ["a", "b"], ["roommates"])
        finally:
            col.time.time = saved
        self.assertEqual(len(fake.calls), 1)                      # first search only
        self.assertEqual(len(posts), 2)
        self.assertIn("time budget", col.FAILURES[before]["error"])
        self.assertIn("3 of 4 searches not run", col.FAILURES[before]["error"])

    def test_mode(self):
        self.assertEqual(col.reddit_mode(Settings(db_path=":memory:")), "")
        self.assertEqual(col.reddit_mode(self.s), "archive")
        self.assertEqual(col.reddit_mode(replace(self.s, reddit_client_id="i", reddit_client_secret="x")), "api")
        with self.assertRaises(RuntimeError):
            col.collect_reddit(Settings(db_path=":memory:"), ["q"], ["sub"])


if __name__ == "__main__":
    unittest.main()
