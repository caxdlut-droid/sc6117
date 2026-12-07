"""Speed (offline): cluster naming, merge decisions and the competitor scan run in parallel, and
give exactly the same result as one call after the other."""
import json
import re
import threading
import time
import unittest
from types import SimpleNamespace

import numpy as np

from sv import m5_competitors as m5
from sv.config import Settings
from sv.db import Database
from sv.llm import LLM
from sv.m2_cluster import merge_duplicates


class SlowMergeClient:
    """OpenAI-style fake judge: clusters whose names share their first word are the same problem.
    Each call takes a little time and the highest number of simultaneous calls is recorded."""

    def __init__(self, delay=0.02):
        self.delay, self.calls, self.active, self.peak = delay, 0, 0, 0
        self.lock = threading.Lock()
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kw):
        with self.lock:
            self.calls += 1
            self.active += 1
            self.peak = max(self.peak, self.active)
        time.sleep(self.delay)
        user = kw["messages"][1]["content"]
        a, b = re.findall(r"Canonical problem: (\w+)", user)
        same = a == b
        out = {"is_same_problem": same, "merged_canonical_pain": f"{a} problem" if same else "",
               "reason": "r", "confidence": 0.9}
        with self.lock:
            self.active -= 1
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(out)))],
                               usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5))


def clusters_and_embeddings(n_topics=4, per_topic=3):
    """n_topics * per_topic clusters of 2 items; clusters of one topic sit close together."""
    rng = np.random.default_rng(0)
    clusters, vecs, quotes, pos = [], [], [], {}
    for t in range(n_topics):
        base = rng.normal(size=16)
        for k in range(per_topic):
            members = []
            for m in range(2):
                iid = f"t{t}c{k}m{m}"
                pos[iid] = len(quotes)
                quotes.append(f"quote {iid}")
                vecs.append(base + 0.05 * rng.normal(size=16))
                members.append(iid)
            clusters.append({"members": members, "outliers": [], "canonical": f"topic{t} variant {k}",
                             "reason": "", "method": "agglomerative"})
    return clusters, quotes, pos, np.array(vecs, dtype=np.float32)


class MergeParallelTest(unittest.TestCase):
    def run_merge(self, workers):
        s = Settings(db_path=":memory:", workers=workers)
        client = SlowMergeClient()
        llm = LLM(s, Database(":memory:"), client)
        clusters, quotes, pos, emb = clusters_and_embeddings()
        t = time.time()
        merged, decisions = merge_duplicates(llm, s, clusters, quotes, pos, emb)
        return merged, decisions, client, time.time() - t

    def test_same_decisions_in_parallel_and_faster(self):
        m1, d1, c1, t1 = self.run_merge(workers=1)
        m8, d8, c8, t8 = self.run_merge(workers=8)
        self.assertEqual([sorted(c["members"]) for c in m1], [sorted(c["members"]) for c in m8])
        self.assertEqual([(d["a"], d["b"], d["same_problem"]) for d in d1],
                         [(d["a"], d["b"], d["same_problem"]) for d in d8])
        self.assertEqual(len(m8), 4)                  # one group per topic
        self.assertEqual(c1.peak, 1)
        self.assertGreater(c8.peak, 1)                # the judge was asked several pairs at once
        self.assertLess(t8, t1)


class CompetitorParallelTest(unittest.TestCase):
    def setUp(self):
        self._orig = {k: getattr(m5, k) for k in ("scan_one", "load_fits")}

    def tearDown(self):
        for k, v in self._orig.items():
            setattr(m5, k, v)

    def test_pains_are_scanned_at_once_in_their_order(self):
        active, peak, lock = [0], [0], threading.Lock()

        def slow_scan(llm, db, s, idea):
            with lock:
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            time.sleep(0.05)
            with lock:
                active[0] -= 1
            return {"cluster_id": idea["cluster_id"]}
        m5.scan_one = slow_scan
        m5.load_fits = lambda db, selected_only=False: [
            {"cluster_id": "C2", "matches_idea": False}, {"cluster_id": "C1", "matches_idea": True},
            {"cluster_id": "C3", "matches_idea": False}]
        out = m5.run_competitors(None, Database(":memory:"), Settings(db_path=":memory:"), top=3)
        self.assertEqual([x["cluster_id"] for x in out], ["C1", "C2", "C3"])   # idea's pain first
        self.assertEqual(peak[0], 3)

    def test_pmap_keeps_order(self):
        self.assertEqual(m5._pmap(lambda x: (time.sleep(0.01 * (5 - x)), x)[1], list(range(5)), 4), list(range(5)))
        self.assertEqual(m5._pmap(lambda x: x * 2, [3], 4), [6])


if __name__ == "__main__":
    unittest.main()
