"""Offline tests of the pure logic: quote check, scoring formula, sensitivity, schemas,
M1 checks and the DeepSeek wrapper (fake client). No API key, no network."""
import json
import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from pydantic import ValidationError

from sv.config import Settings
from sv.db import Database
from sv.llm import LLM, StructureError
from sv.m1_profile import is_vague_skill, missing_fields, next_questions
from sv.m2_cluster import cluster_embeddings, group_labels, merge_candidates, merge_duplicates
from sv.m3_score import forced_not_willing
from sv.m4_fit import cited_ok, profile_block
from sv.schemas import PainExtraction, SignalAnnotation
from sv.scoring import (ItemSignal, dedupe_by_author, frequency_score, payment_score, perturbed_weights,
                        recency_score, score_cluster, sensitivity)
from sv.textutil import age_months, hash_author, quote_ok


def sig(i, author="a", platform="reddit", age=1.0, emo=3, pay="none"):
    return ItemSignal(f"i{i}", author or "", platform, age, emo, pay, f"http://x/{i}", "q")


class QuoteTests(unittest.TestCase):
    POST = "I really HATE tracking my   expenses in Excel.\nAnyone know a better way?"

    def test_substring_after_normalisation(self):
        self.assertTrue(quote_ok(self.POST, "hate tracking my expenses in excel."))

    def test_fullwidth_normalised_by_nfkc(self):
        self.assertTrue(quote_ok("price is ＄５ per month", "$5 per month"))

    def test_paraphrase_and_fabrication_rejected(self):
        self.assertFalse(quote_ok(self.POST, "expense tracking in spreadsheets is boring"))
        self.assertFalse(quote_ok(self.POST, "I would pay $20 a month"))

    def test_empty_and_whitespace_rejected(self):
        self.assertFalse(quote_ok(self.POST, ""))
        self.assertFalse(quote_ok(self.POST, "   "))

    def test_author_hash_is_salted_and_stable(self):
        self.assertEqual(hash_author("bob", "s1"), hash_author("bob", "s1"))
        self.assertNotEqual(hash_author("bob", "s1"), hash_author("bob", "s2"))
        self.assertTrue(hash_author("bob", "s").startswith("sha256:"))
        self.assertEqual(hash_author(None, "s"), "")


class ScoringTests(unittest.TestCase):
    def test_frequency_formula(self):
        self.assertEqual(frequency_score(0), 0.0)
        self.assertAlmostEqual(frequency_score(5), math.log(6) / math.log(31))
        self.assertEqual(frequency_score(30), 1.0)
        self.assertEqual(frequency_score(500), 1.0)

    def test_recency_half_life(self):
        self.assertAlmostEqual(recency_score([sig(1, age=12.0)]), 0.5)
        self.assertAlmostEqual(recency_score([sig(1, age=0.0)]), 1.0)
        self.assertAlmostEqual(recency_score([sig(1, age=None)]), 0.5)

    def test_payment_weights_and_cap(self):
        self.assertAlmostEqual(payment_score([sig(1, pay="workaround"), sig(2, pay="switching_intent")]), 0.4)
        self.assertEqual(payment_score([sig(i, f"a{i}", pay="explicit_wtp") for i in range(5)]), 1.0)

    def test_one_vote_per_author_keeps_strongest(self):
        out = dedupe_by_author([sig(1, "a"), sig(2, "a", pay="explicit_wtp"), sig(3, "b")])
        self.assertEqual(len(out), 2)
        self.assertIn("i2", {i.item_id for i in out})
        self.assertEqual(len(dedupe_by_author([sig(1, None), sig(2, None)])), 2)

    def test_total_matches_workflow_formula(self):
        items = [sig(i, f"a{i}", platform=("reddit", "hackernews")[i % 2], age=12.0, emo=5,
                     pay="explicit_wtp") for i in range(5)]
        r = score_cluster("C1", "p", items)
        f = math.log(6) / math.log(31)
        expected = 100 * (0.30 * f + 0.25 * 1.0 + 0.20 * 0.5 + 0.25 * 1.0)
        self.assertAlmostEqual(r["evidence_score"], round(expected, 2), places=1)
        self.assertEqual(r["flags"], [])
        self.assertEqual(set(r), {"cluster_id", "canonical_pain", "n_items", "n_authors", "n_platforms",
                                  "scores", "evidence_score", "weights", "flags", "evidence"})

    def test_flags(self):
        weak = score_cluster("C", "p", [sig(1, "a", age=40), sig(2, "b", age=40)])
        self.assertEqual(weak["flags"], ["low_evidence", "single_platform", "stale", "no_payment_signal"])
        # 6 authors but a single platform is still low_evidence (workflow penalty rule)
        one_platform = score_cluster("C", "p", [sig(i, f"a{i}", pay="workaround") for i in range(6)])
        self.assertIn("low_evidence", one_platform["flags"])

    def test_perturbation_renormalises(self):
        variants = perturbed_weights({"frequency": .3, "emotion": .25, "recency": .2, "payment": .25}, 0.1)
        self.assertEqual(len(variants), 8)
        for _, w in variants:
            self.assertAlmostEqual(sum(w.values()), 1.0)

    def test_sensitivity_dominant_cluster_always_top(self):
        comps = {f"C{i}": dict(frequency=v, emotion=v, recency=v, payment=v)
                 for i, v in enumerate([0.9, 0.7, 0.5, 0.3, 0.2, 0.1])}
        out = sensitivity(comps, {"frequency": .3, "emotion": .25, "recency": .2, "payment": .25}, k=5)
        self.assertEqual(out["base_top_k"], ["C0", "C1", "C2", "C3", "C4"])
        self.assertEqual(out["in_top_k_share"]["C0"], 1.0)
        self.assertEqual(out["in_top_k_share"]["C5"], 0.0)
        self.assertEqual(out["mean_jaccard"], 1.0)


class SchemaTests(unittest.TestCase):
    BASE = {"is_pain_point": True, "pain_summary": "x", "quote": "q", "pain_type": "time",
            "target_user": "students", "workaround_mentioned": None,
            "willingness_to_pay_signal": "none", "confidence": 0.5}

    def test_long_strings_truncated_and_confidence_clamped(self):
        d = PainExtraction.model_validate({**self.BASE, "quote": "a" * 500, "confidence": 1.7})
        self.assertEqual(len(d.quote), 300)
        self.assertEqual(d.confidence, 1.0)

    def test_enum_extra_keys_and_ranges_rejected(self):
        with self.assertRaises(ValidationError):
            PainExtraction.model_validate({**self.BASE, "pain_type": "money"})
        with self.assertRaises(ValidationError):
            PainExtraction.model_validate({**self.BASE, "extra": 1})
        with self.assertRaises(ValidationError):
            SignalAnnotation.model_validate({"emotion_intensity": 6, "emotion_evidence": "",
                                             "payment_signal": "none", "payment_evidence": ""})

    def test_schema_shown_to_model_has_workflow_constraints(self):
        sch = PainExtraction.model_json_schema()
        self.assertFalse(sch["additionalProperties"])
        self.assertEqual(sch["properties"]["quote"]["maxLength"], 300)


class M1Tests(unittest.TestCase):
    def test_vague_skills_and_missing_fields(self):
        self.assertTrue(is_vague_skill("I can code"))
        self.assertFalse(is_vague_skill("Python, 2 years, Django"))
        p = {"interests": ["fintech"], "skills": ["coding"], "budget_sgd": 0, "hours_per_week": None,
             "network": [], "location": "Singapore", "vague_fields": [], "follow_up_questions": []}
        self.assertEqual(missing_fields(p), ["skills", "hours_per_week", "network"])
        self.assertEqual(len(next_questions(p)), 3)

    def test_complete_profile_asks_nothing(self):
        p = {"interests": ["fintech"], "skills": ["Python, 3 years"], "budget_sgd": 500, "hours_per_week": 10,
             "network": ["NTU students"], "location": "Singapore", "vague_fields": [],
             "follow_up_questions": ["Anything else?"]}
        self.assertEqual(next_questions(p), [])


class ClusterTests(unittest.TestCase):
    def test_two_groups_and_noise(self):
        rng = np.random.default_rng(0)
        a = np.array([1, 0, 0]) + rng.normal(0, 0.01, (4, 3))
        b = np.array([0, 1, 0]) + rng.normal(0, 0.01, (4, 3))
        for method in ("hdbscan", "agglomerative"):
            labels = cluster_embeddings(np.vstack([a, b, [[0, 0, 1]]]), method)
            groups = group_labels(labels)
            self.assertIn([0, 1, 2, 3], groups, method)
            self.assertIn([4, 5, 6, 7], groups, method)
        self.assertEqual(list(cluster_embeddings(np.ones((1, 3)))), [0])


class StubEmbedder:
    def __init__(self, vecs):
        self.vecs = vecs

    def embed(self, texts):
        return np.array([self.vecs[t] for t in texts], dtype=np.float32)


class StubMergeLLM:
    def __init__(self, same, name=""):
        self.same, self.name, self.calls, self.users = same, name, 0, []

    def json(self, schema, system, user, **kw):
        self.calls += 1
        self.users.append(user)
        same = self.same(user)
        return schema(is_same_problem=same, merged_canonical_pain=self.name if same else "")


class MergeTests(unittest.TestCase):
    def setUp(self):
        n = lambda v: np.array(v) / np.linalg.norm(v)  # noqa: E731
        self.vecs = {"daily entry cap": n([1, 0, 0]), "limit on entries per day": n([0.95, 0.31, 0]),
                     "too many ads": n([0.8, 0.6, 0]), "login fails": n([0, 0, 1])}
        mk = lambda name, members: {"members": members, "outliers": [], "canonical": name,  # noqa: E731
                                    "reason": "r", "method": "agglomerative"}
        self.clusters = [mk("daily entry cap", ["a", "b", "c"]), mk("limit on entries per day", ["d", "e"]),
                         mk("too many ads", ["f", "g"]), mk("login fails", ["h", "i"])]
        self.summ, self.pos = list("abcdefghi"), {c: i for i, c in enumerate("abcdefghi")}

    def test_candidates_need_similarity_and_a_multi_item_side(self):
        emb = StubEmbedder(self.vecs).embed([c["canonical"] for c in self.clusters])
        pairs = merge_candidates(emb, [3, 2, 2, 2], 0.8, 10)
        self.assertEqual({(i, j) for i, j, _, _ in pairs}, {(0, 1), (0, 2), (1, 2)})
        self.assertEqual(merge_candidates(emb, [1, 1, 1, 1], 0.8, 10), [])

    def test_knn_gate_adds_nearest_large_clusters_only(self):
        emb = StubEmbedder(self.vecs).embed([c["canonical"] for c in self.clusters])
        # threshold 0.99 disables the similarity gate; k-NN among clusters with >= 3 members
        pairs = merge_candidates(emb, [3, 3, 3, 1], 0.99, 10, knn_k=1, knn_min_size=3)
        self.assertEqual({(i, j) for i, j, _, _ in pairs}, {(0, 1), (1, 2)})   # each one's nearest
        self.assertTrue(all(via for *_, via in pairs))

    def test_only_llm_confirmed_pairs_merge_and_largest_name_wins(self):
        llm = StubMergeLLM(lambda u: "ads" not in u)
        s = Settings(merge_similarity=0.8)
        out, dec = merge_duplicates(llm, StubEmbedder(self.vecs), s, self.clusters, self.summ, self.pos)
        names = sorted((c["canonical"], len(c["members"])) for c in out)
        self.assertEqual(names, [("daily entry cap", 5), ("login fails", 2), ("too many ads", 2)])
        merged = next(c for c in out if c["canonical"] == "daily entry cap")
        self.assertIn("limit on entries per day", merged["reason"])
        self.assertEqual(sum(d["same_problem"] for d in dec), 1)
        # the judge sees canonical statements and verbatim quotes, as the prompt promises
        self.assertIn("Cluster A\nCanonical problem: daily entry cap\nUser quotes (verbatim):\n- \"a\"", llm.users[0])
        self.assertIn("Cluster B\nCanonical problem: limit on entries per day", llm.users[0])

    def test_merged_name_from_llm_is_used_when_valid(self):
        llm = StubMergeLLM(lambda u: "ads" not in u, name="Free tier blocks adding more than a few expenses per day")
        out, dec = merge_duplicates(llm, StubEmbedder(self.vecs), Settings(merge_similarity=0.8),
                                    self.clusters, self.summ, self.pos)
        merged = next(c for c in out if len(c["members"]) == 5)
        self.assertEqual(merged["canonical"], "Free tier blocks adding more than a few expenses per day")
        self.assertEqual(dec[0]["note"], "")

    def test_merged_name_over_25_words_falls_back(self):
        llm = StubMergeLLM(lambda u: "ads" not in u, name=" ".join(["word"] * 26))
        out, dec = merge_duplicates(llm, StubEmbedder(self.vecs), Settings(merge_similarity=0.8),
                                    self.clusters, self.summ, self.pos)
        self.assertIn("daily entry cap", [c["canonical"] for c in out])
        self.assertIn("over 25 words", dec[0]["note"])

    def test_merges_do_not_chain(self):
        a = np.array([1.0, 0, 0])
        b = np.array([0.95, 0.3122, 0])
        c = np.array([0.80, 0.42, 0.4282])
        vecs = {"A": a / np.linalg.norm(a), "B": b / np.linalg.norm(b), "C": c / np.linalg.norm(c)}
        mk = lambda name, members: {"members": members, "outliers": [], "canonical": name,  # noqa: E731
                                    "reason": "r", "method": "agglomerative"}
        clusters = [mk("A", ["a1", "a2", "a3"]), mk("B", ["b1", "b2"]), mk("C", ["c1", "c2"])]
        summ = ["a1", "a2", "a3", "b1", "b2", "c1", "c2"]
        pos = {x: k for k, x in enumerate(summ)}
        # The judge accepts A~B and B~C but rejects A~C.
        same = lambda u: not ("Canonical problem: A\n" in u and "Canonical problem: C\n" in u)  # noqa: E731
        out, dec = merge_duplicates(StubMergeLLM(same), StubEmbedder(vecs), Settings(merge_similarity=0.78),
                                    clusters, summ, pos)
        self.assertEqual(sorted(len(c["members"]) for c in out), [2, 5])
        self.assertEqual([(d["a"], d["b"], d["same_problem"]) for d in dec], [("A", "B", True), ("A", "C", False)])

    def test_rejected_pairs_stay_apart(self):
        llm = StubMergeLLM(lambda u: False)
        out, _ = merge_duplicates(llm, StubEmbedder(self.vecs), Settings(), self.clusters, self.summ, self.pos)
        self.assertEqual(len(out), 4)


class CitationTests(unittest.TestCase):
    BLOCK = profile_block("Skills: Python, 2 years, built Flask web apps\nHours per week: 10.0", 80.0)

    def test_whole_and_joined_citations(self):
        self.assertTrue(cited_ok(self.BLOCK, "Python, 2 years, built Flask web apps"))
        self.assertTrue(cited_ok(self.BLOCK, "Available build time: 80 hours (hours_per_week * 8 weeks)"))
        self.assertTrue(cited_ok(self.BLOCK, "Hours per week: 10.0; Available build time: 80 hours"))
        self.assertTrue(cited_ok(self.BLOCK, "Hours per week: 10.0, Available build time: 80 hours"))

    def test_invented_parts_rejected(self):
        self.assertFalse(cited_ok(self.BLOCK, "Hours per week: 10.0; knows many landlords"))
        self.assertFalse(cited_ok(self.BLOCK, "React Native, 3 years"))
        self.assertFalse(cited_ok(self.BLOCK, ""))


class PaymentGuardTests(unittest.TestCase):
    def test_forced_payment_is_not_willingness(self):
        for e in ("unless you pay for pro", "have to pay even for an app like this",
                  "You'll need to purchase it if you don't want big ads"):
            self.assertTrue(forced_not_willing(e), e)
        for e in ("I'd happily pay a small one-time fee", "for $10 I would definitely pay for it",
                  "would've paid for pro", "I don't mind paying if I have to"):
            self.assertFalse(forced_not_willing(e), e)


def fake_response(content: str):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
                           usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5))


class FakeClient:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return fake_response(self.replies.pop(0))


class LLMWrapperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(str(Path(self.tmp.name) / "t.db"))
        self.s = Settings()

    def tearDown(self):
        self.tmp.cleanup()

    def test_json_mode_schema_in_prompt_and_cache(self):
        good = json.dumps({"emotion_intensity": 3, "emotion_evidence": "hate", "payment_signal": "none",
                           "payment_evidence": ""})
        client = FakeClient([good])
        llm = LLM(self.s, self.db, client)
        a = llm.json(SignalAnnotation, "sys json", "user")
        self.assertEqual(a.emotion_intensity, 3)
        kw = client.calls[0]
        self.assertEqual(kw["response_format"], {"type": "json_object"})
        self.assertEqual(kw["model"], "deepseek-chat")
        self.assertIn('"emotion_intensity"', kw["messages"][0]["content"])
        llm.json(SignalAnnotation, "sys json", "user")          # served from cache
        self.assertEqual(len(client.calls), 1)

    def test_one_repair_then_success(self):
        good = json.dumps({"emotion_intensity": 2, "emotion_evidence": "", "payment_signal": "none",
                           "payment_evidence": ""})
        client = FakeClient(['{"emotion_intensity": 9}', good])
        a = LLM(self.s, self.db, client).json(SignalAnnotation, "sys json", "u")
        self.assertEqual(a.emotion_intensity, 2)
        self.assertEqual(len(client.calls[1]["messages"]), 4)   # error fed back once

    def test_two_failures_raise_structure_error(self):
        client = FakeClient(["not json", "{}"])
        with self.assertRaises(StructureError):
            LLM(self.s, self.db, client).json(SignalAnnotation, "sys json", "u2")
        usage = self.db.query("SELECT SUM(1-ok) failed FROM llm_usage")[0]["failed"]
        self.assertEqual(usage, 2)


class DateTests(unittest.TestCase):
    def test_age_months(self):
        self.assertIsNone(age_months(None))
        self.assertIsNone(age_months("not-a-date"))
        self.assertGreater(age_months("2020-01-01T00:00:00Z"), 12)


if __name__ == "__main__":
    unittest.main()
