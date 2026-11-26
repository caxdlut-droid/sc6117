"""Offline tests for the pure logic (no API key, no network, no pydantic needed).
Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sv.core.clustering import cluster_embeddings, cosine_sim  # noqa: E402
from sv.core.scoring import (ItemSignal, dedupe_by_author, frequency_score,  # noqa: E402
                             payment_score, recency_score, score_cluster, sensitivity_top_k)
from sv.core.textutil import age_months, verify_quote  # noqa: E402


def sig(i, author="a", platform="reddit", age=1.0, emo=3, pay="none"):
    return ItemSignal(f"i{i}", author or "", platform, age, emo, pay, f"http://x/{i}", "q")


class QuoteTests(unittest.TestCase):
    POST = "I really hate tracking my expenses in Excel, it's SO tedious.\nAnyone know a better way?"

    def test_exact_after_normalisation(self):
        self.assertEqual(verify_quote(self.POST, "hate tracking my expenses in excel, it\u2019s so tedious"),
                         (True, "exact"))

    def test_fabricated_quote_rejected(self):
        self.assertFalse(verify_quote(self.POST, "I would happily pay $20 a month for this")[0])

    def test_fuzzy_allows_tiny_edge_difference(self):
        ok, method = verify_quote(self.POST, "hate tracking my expenses in Excel, it's SO tedious. Anyone know a better wayyy")
        self.assertTrue(ok)
        self.assertEqual(method, "fuzzy")

    def test_paraphrase_rejected(self):
        self.assertFalse(verify_quote(self.POST, "expense tracking in spreadsheets is boring")[0])

    def test_empty_rejected(self):
        self.assertEqual(verify_quote(self.POST, "  "), (False, "empty"))


class ScoringTests(unittest.TestCase):
    def test_frequency_monotonic_and_capped(self):
        vals = [frequency_score(n) for n in (0, 1, 5, 30, 300)]
        self.assertEqual(vals[0], 0.0)
        self.assertEqual(vals[3], 1.0)
        self.assertEqual(vals[4], 1.0)
        self.assertTrue(vals[1] < vals[2] < vals[3])

    def test_recency_half_life(self):
        self.assertAlmostEqual(recency_score([sig(1, age=12.0)]), 0.5)
        self.assertAlmostEqual(recency_score([sig(1, age=0.0)]), 1.0)

    def test_payment_capped_at_one(self):
        items = [sig(i, author=f"a{i}", pay="explicit_wtp") for i in range(5)]
        self.assertEqual(payment_score(items), 1.0)

    def test_one_vote_per_author(self):
        items = [sig(1, "a", pay="none"), sig(2, "a", pay="explicit_wtp"), sig(3, "b")]
        out = dedupe_by_author(items)
        self.assertEqual(len(out), 2)
        self.assertIn("explicit_wtp", {i.payment_signal for i in out})

    def test_anonymous_items_stay_distinct(self):
        self.assertEqual(len(dedupe_by_author([sig(1, None), sig(2, None)])), 2)

    def test_flags_and_qualification(self):
        weak = score_cluster("C1", "p", [sig(1, "a"), sig(2, "b")])
        self.assertIn("low_evidence", weak["flags"])
        self.assertIn("single_platform", weak["flags"])
        self.assertIn("no_payment_signal", weak["flags"])
        self.assertFalse(weak["qualifies"])
        strong_items = [sig(i, f"a{i}", platform=("reddit" if i % 2 else "hackernews"),
                            emo=4, pay="explicit_wtp") for i in range(8)]
        strong = score_cluster("C2", "p", strong_items)
        self.assertTrue(strong["qualifies"])
        self.assertGreater(strong["evidence_score"], weak["evidence_score"])
        self.assertTrue(0 <= strong["evidence_score"] <= 100)

    def test_weights_are_normalised(self):
        items = [sig(i, f"a{i}") for i in range(6)]
        a = score_cluster("C", "p", items, {"frequency": .3, "emotion": .25, "recency": .2, "payment": .25})
        b = score_cluster("C", "p", items, {"frequency": 3, "emotion": 2.5, "recency": 2, "payment": 2.5})
        self.assertAlmostEqual(a["evidence_score"], b["evidence_score"], places=1)

    def test_sensitivity_dominant_cluster_always_top(self):
        comps = {"best": dict(frequency=.9, emotion=.9, recency=.9, payment=.9),
                 "mid": dict(frequency=.5, emotion=.5, recency=.5, payment=.5),
                 "low": dict(frequency=.1, emotion=.1, recency=.1, payment=.1)}
        out = sensitivity_top_k(comps, {"frequency": .3, "emotion": .25, "recency": .2, "payment": .25}, k=1)
        self.assertEqual(out["best"], 1.0)
        self.assertEqual(out["low"], 0.0)


class ClusterTests(unittest.TestCase):
    def test_two_groups_split_and_singletons_work(self):
        rng = np.random.default_rng(0)
        a = np.array([1, 0, 0]) + rng.normal(0, 0.02, (4, 3))
        b = np.array([0, 1, 0]) + rng.normal(0, 0.02, (4, 3))
        labels = cluster_embeddings(np.vstack([a, b]), 0.35)
        self.assertEqual(len(set(labels)), 2)
        self.assertEqual(len(set(labels[:4])), 1)
        self.assertEqual(list(cluster_embeddings(np.ones((1, 3)), 0.35)), [0])
        self.assertEqual(len(cluster_embeddings(np.empty((0, 3)), 0.35)), 0)

    def test_cosine_sim_identity(self):
        v = np.array([1.0, 2.0, 3.0])
        self.assertAlmostEqual(float(cosine_sim(v, v)[0, 0]), 1.0)


class DateTests(unittest.TestCase):
    def test_age_months(self):
        self.assertIsNone(age_months(None))
        self.assertIsNone(age_months("not-a-date"))
        self.assertGreater(age_months("2020-01-01T00:00:00Z"), 12)


if __name__ == "__main__":
    unittest.main()
