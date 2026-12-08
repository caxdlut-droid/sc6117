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
    def __init__(self, fail_first=False, error=None):
        self.calls, self.fail_first, self.error = [], fail_first, error

    def __call__(self, url, params=None, headers=None, timeout=None):
        self.calls.append((url, dict(params or {})))
        if self.fail_first and len(self.calls) == 1:
            return SimpleNamespace(status_code=429, headers={"Retry-After": "0"})
        data = {"error": self.error} if self.error else {"data": POSTS if url.endswith("/posts/search") else COMMENTS}
        return SimpleNamespace(status_code=200, headers={}, json=lambda: data, raise_for_status=lambda: None)


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self._get, self._sleep = col.requests.get, col.time.sleep
        col.time.sleep = lambda x: None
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

    def test_mode(self):
        self.assertEqual(col.reddit_mode(Settings(db_path=":memory:")), "")
        self.assertEqual(col.reddit_mode(self.s), "archive")
        self.assertEqual(col.reddit_mode(replace(self.s, reddit_client_id="i", reddit_client_secret="x")), "api")
        with self.assertRaises(RuntimeError):
            col.collect_reddit(Settings(db_path=":memory:"), ["q"], ["sub"])


if __name__ == "__main__":
    unittest.main()
