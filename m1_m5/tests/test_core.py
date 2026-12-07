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
from sv.m2_cluster import (accept_outliers, cluster_centroids, cluster_embeddings, group_labels, log_merges,
                           merge_candidates, merge_duplicates)
from sv.m3_score import forced_not_willing
from sv.m4_fit import cited_ok, profile_block, select_shortlist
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

    def test_indirect_signals_capped_at_half(self):
        five_workarounds = [sig(i, f"a{i}", pay="workaround") for i in range(5)]       # raw 3.0
        self.assertEqual(payment_score(five_workarounds), 0.5)
        mixed = [sig(i, f"s{i}", pay="switching_intent") for i in range(3)]            # raw 1.8 -> 1.5
        self.assertEqual(payment_score(mixed), 0.5)
        # direct signals still count fully on top of the capped indirect part
        self.assertEqual(payment_score(five_workarounds + [sig(9, "d", pay="explicit_wtp")]), (1 + 1.5) / 3)
        self.assertEqual(payment_score([sig(i, f"c{i}", pay="current_spend") for i in range(2)]), 2 / 3)
        self.assertEqual(payment_score(five_workarounds + [sig(8, "x", pay="explicit_wtp"),
                                                           sig(9, "y", pay="current_spend")]), 1.0)
        self.assertEqual(payment_score([sig(1, pay="none")]), 0.0)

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
                                  "scores", "evidence_score", "weights", "flags", "payment_breakdown",
                                  "evidence"})
        self.assertEqual(r["payment_breakdown"], {"already_paying": 0, "stated_wtp": 5, "indirect": 0, "none": 0})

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


class StubMergeLLM:
    def __init__(self, same, name=""):
        self.same, self.name, self.calls, self.users = same, name, 0, []

    def json(self, schema, system, user, **kw):
        self.calls += 1
        self.users.append(user)
        same = self.same(user)
        return schema(is_same_problem=same, merged_canonical_pain=self.name if same else "",
                      reason="stub reason", confidence=1.4)   # out of range on purpose: clamped to 1


def item_embeddings(clusters, vecs):
    """Each member gets its cluster's vector, so every centroid equals that vector."""
    ids = [m for c in clusters for m in c["members"]]
    emb = np.array([vecs[c["canonical"]] for c in clusters for _ in c["members"]], dtype=np.float32)
    return ids, {m: k for k, m in enumerate(ids)}, emb


class MergeTests(unittest.TestCase):
    def setUp(self):
        n = lambda v: np.array(v) / np.linalg.norm(v)  # noqa: E731
        self.vecs = {"daily entry cap": n([1, 0, 0]), "limit on entries per day": n([0.95, 0.31, 0]),
                     "too many ads": n([0.8, 0.6, 0]), "login fails": n([0, 0, 1])}
        mk = lambda name, members: {"members": members, "outliers": [], "canonical": name,  # noqa: E731
                                    "reason": "r", "method": "agglomerative"}
        self.clusters = [mk("daily entry cap", ["a", "b", "c"]), mk("limit on entries per day", ["d", "e"]),
                         mk("too many ads", ["f", "g"]), mk("login fails", ["h", "i"])]
        self.quotes, self.pos, self.emb = item_embeddings(self.clusters, self.vecs)
        self.same_entries = lambda u: "ads" not in u and "login" not in u  # noqa: E731

    def run_merge(self, llm, **settings):
        return merge_duplicates(llm, Settings(**settings), self.clusters, self.quotes, self.pos, self.emb)

    def test_centroid_is_mean_of_member_embeddings(self):
        emb = np.array([[1, 0], [0, 1], [1, 0]], dtype=np.float32)
        cent = cluster_centroids([{"members": ["x", "y"]}, {"members": ["z"]}], emb, {"x": 0, "y": 1, "z": 2})
        np.testing.assert_allclose(cent, [[0.70710677, 0.70710677], [1, 0]], rtol=1e-6)

    def test_candidates_are_top_k_neighbours_by_centroid(self):
        cent = cluster_centroids(self.clusters, self.emb, self.pos)
        # k=1: 0<->1 (0.950), 2->1 (0.946), 3 has no similar cluster but still gets its nearest
        self.assertEqual({(i, j) for i, j, _ in merge_candidates(cent, [3, 2, 2, 2], k=1, min_size=2)},
                         {(0, 1), (1, 2), (0, 3)})
        # clusters below min_size are left out entirely
        self.assertEqual({(i, j) for i, j, _ in merge_candidates(cent, [3, 2, 2, 1], k=3, min_size=2)},
                         {(0, 1), (0, 2), (1, 2)})
        self.assertEqual(merge_candidates(cent, [3, 2, 2, 2], k=0), [])

    def test_only_llm_confirmed_pairs_merge_and_largest_name_wins(self):
        llm = StubMergeLLM(self.same_entries)
        out, dec = self.run_merge(llm)
        names = sorted((c["canonical"], len(c["members"])) for c in out)
        self.assertEqual(names, [("daily entry cap", 5), ("login fails", 2), ("too many ads", 2)])
        merged = next(c for c in out if c["canonical"] == "daily entry cap")
        self.assertIn("limit on entries per day", merged["reason"])
        self.assertEqual(sum(d["same_problem"] for d in dec), 1)
        # the judge sees canonical statements and verbatim quotes, as the prompt promises
        self.assertIn("Cluster A\nCanonical problem: daily entry cap\nUser quotes (verbatim):\n- \"a\"", llm.users[0])
        self.assertIn("Cluster B\nCanonical problem: limit on entries per day", llm.users[0])

    def test_decisions_carry_reason_confidence_and_similarity(self):
        _, dec = self.run_merge(StubMergeLLM(self.same_entries))
        d = dec[0]
        self.assertEqual((d["reason"], d["confidence"], d["a_size"], d["b_size"]), ("stub reason", 1.0, 3, 2))
        self.assertAlmostEqual(d["centroid_similarity"], 0.9507, places=3)

    def test_merge_log_table_keeps_every_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "m.db"))
            _, dec = self.run_merge(StubMergeLLM(self.same_entries))
            log_merges(db, dec)
            rows = db.query("SELECT a, b, is_same_problem, reason, confidence, centroid_similarity FROM merge_log")
            self.assertEqual(len(rows), len(dec))
            self.assertEqual(rows[0]["reason"], "stub reason")
            self.assertEqual(rows[0]["confidence"], 1.0)
            self.assertEqual(db.query("SELECT DISTINCT round FROM merge_log")[0]["round"], 1)
            log_merges(db, dec)   # a second run is appended, not overwritten
            self.assertEqual(db.query("SELECT COUNT(*) n FROM merge_log")[0]["n"], 2 * len(dec))

    def test_merged_name_from_llm_is_used_when_valid(self):
        llm = StubMergeLLM(self.same_entries, name="Free tier blocks adding more than a few expenses per day")
        out, dec = self.run_merge(llm)
        merged = next(c for c in out if len(c["members"]) == 5)
        self.assertEqual(merged["canonical"], "Free tier blocks adding more than a few expenses per day")
        self.assertEqual(dec[0]["note"], "")

    def test_merged_name_over_25_words_falls_back(self):
        out, dec = self.run_merge(StubMergeLLM(self.same_entries, name=" ".join(["word"] * 26)))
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
        quotes, pos, emb = item_embeddings(clusters, vecs)
        # The judge accepts A~B and B~C but rejects A~C.
        same = lambda u: not ("Canonical problem: A\n" in u and "Canonical problem: C\n" in u)  # noqa: E731
        out, dec = merge_duplicates(StubMergeLLM(same), Settings(), clusters, quotes, pos, emb)
        self.assertEqual(sorted(len(c["members"]) for c in out), [2, 5])
        self.assertEqual([(d["a"], d["b"], d["same_problem"]) for d in dec], [("A", "B", True), ("A", "C", False)])

    def two_families(self):
        n = lambda v: np.array(v) / np.linalg.norm(v)  # noqa: E731
        vecs = {"cap a": n([1, 0, 0]), "cap b": n([0.99, 0.14, 0]),        # near-duplicates
                "pay a": n([0.6, 0.8, 0]), "pay b": n([0.5, 0.866, 0]),     # near-duplicates
                "login a": n([0, 0, 1]), "login b": n([0, 0.14, 0.99])}
        mk = lambda name, members: {"members": members, "outliers": [], "canonical": name,  # noqa: E731
                                    "reason": "r", "method": "agglomerative"}
        clusters = [mk(k, [f"{k}{i}" for i in range(2)]) for k in vecs]
        return clusters, item_embeddings(clusters, vecs)

    def test_later_round_merges_groups_whose_slots_were_taken_by_duplicates(self):
        clusters, (quotes, pos, emb) = self.two_families()
        same = lambda u: "login" not in u  # noqa: E731   cap and pay are the same root problem here
        out, dec = merge_duplicates(StubMergeLLM(same), Settings(merge_knn_k=1), clusters, quotes, pos, emb)
        # round 1 (k=1): cap a~cap b and pay a~pay b only; cap and pay never meet
        self.assertEqual([(d["round"], d["same_problem"]) for d in dec if d["round"] == 1].count((1, True)), 2)
        self.assertFalse(any({d["a"], d["b"]} & {"pay a", "pay b"} and {d["a"], d["b"]} & {"cap a", "cap b"}
                             for d in dec if d["round"] == 1))
        # round 2: neighbours recomputed from merged centroids -> cap group meets pay group
        r2 = [d for d in dec if d["round"] == 2 and d["same_problem"]]
        self.assertEqual(len(r2), 1)
        self.assertEqual(sorted(len(c["members"]) for c in out), [2, 2, 8])
        # a question with the same names and quotes is never asked twice
        asked = [(d["a"], d["b"]) for d in dec]
        self.assertEqual(len(asked), len(set(asked)))

    def test_judge_only_ever_sees_original_anchor_names_and_quotes(self):
        clusters, (quotes, pos, emb) = self.two_families()
        llm = StubMergeLLM(lambda u: "login" not in u, name="BROAD MERGED NAME")
        out, dec = merge_duplicates(llm, Settings(merge_knn_k=1), clusters, quotes, pos, emb)
        self.assertTrue(any(d["round"] == 2 and d["same_problem"] for d in dec))
        # merged names are display-only: never shown to the judge, never logged as a side
        self.assertFalse(any("BROAD MERGED NAME" in u for u in llm.users))
        self.assertFalse(any("BROAD MERGED NAME" in (d["a"], d["b"]) for d in dec))
        big = max(out, key=lambda c: len(c["members"]))
        self.assertEqual(big["canonical"], "BROAD MERGED NAME")       # shown in outputs / report
        self.assertIn(big["anchor"], ("cap a", "pay a"))               # an original statement
        # in round 2 each side is the head's original statement with its own original quotes
        r2 = llm.users[[d["round"] for d in dec].index(2)]
        for side in ("cap a", "pay a"):
            if f"Canonical problem: {side}\n" in r2:
                self.assertIn(f'- "{side}0"', r2)

    def test_anchoring_stops_name_drift_from_pulling_in_neighbours(self):
        n = lambda v: np.array(v) / np.linalg.norm(v)  # noqa: E731
        vecs = {"cap a": n([1, 0, 0]), "cap b": n([0.99, 0.14, 0]),
                "price a": n([0.9, 0.44, 0]), "price b": n([0.88, 0.47, 0])}
        mk = lambda name, members: {"members": members, "outliers": [], "canonical": name,  # noqa: E731
                                    "reason": "r", "method": "agglomerative"}
        clusters = [mk(k, [f"{k}{i}" for i in range(2)]) for k in vecs]
        quotes, pos, emb = item_embeddings(clusters, vecs)

        def judge(u):  # merges same-family pairs, and anything described with the broad wording
            if "cap and price" in u:
                return True
            fams = {f for f in ("cap", "price") if f"Canonical problem: {f}" in u}
            return len(fams) == 1
        llm = StubMergeLLM(judge, name="cap and price restrictions")   # a broadened merged name
        out, _ = merge_duplicates(llm, Settings(merge_knn_k=3), clusters, quotes, pos, emb)
        self.assertEqual(sorted(len(c["members"]) for c in out), [4, 4])   # cap and price stay apart

    def test_single_round_setting_keeps_one_pass(self):
        clusters, (quotes, pos, emb) = self.two_families()
        out, dec = merge_duplicates(StubMergeLLM(lambda u: "login" not in u), Settings(merge_knn_k=1, merge_rounds=1),
                                    clusters, quotes, pos, emb)
        self.assertEqual({d["round"] for d in dec}, {1})
        self.assertEqual(sorted(len(c["members"]) for c in out), [2, 2, 4, 4])

    def test_rejected_pairs_stay_apart_and_k0_turns_merging_off(self):
        out, _ = self.run_merge(StubMergeLLM(lambda u: False))
        self.assertEqual(len(out), 4)
        llm = StubMergeLLM(lambda u: True)
        out, dec = self.run_merge(llm, merge_knn_k=0)
        self.assertEqual((len(out), dec, llm.calls), (4, [], 0))


class OutlierGuardTests(unittest.TestCase):
    IDS = ["a", "b", "c", "d", "e"]

    def test_minority_outliers_accepted_and_invented_or_unseen_ids_ignored(self):
        self.assertEqual(accept_outliers(["d", "zzz", "d"], self.IDS, self.IDS), (["d"], ""))
        self.assertEqual(accept_outliers(["d", "e"], self.IDS, self.IDS), (["d", "e"], ""))      # 2 of 5
        # items the LLM was not shown (large clusters are sampled) cannot be flagged
        self.assertEqual(accept_outliers(["e"], self.IDS, ["a", "b", "c", "d"]), ([], ""))

    def test_majority_or_half_flagged_is_rejected_and_cluster_kept_whole(self):
        out, note = accept_outliers(["c", "d", "e"], self.IDS, self.IDS)                       # 3 of 5
        self.assertEqual(out, [])
        self.assertIn("not a minority", note)
        self.assertEqual(accept_outliers(["a", "b"], self.IDS, ["a", "b", "c", "d"])[0], [])   # exactly half
        self.assertEqual(accept_outliers(self.IDS, self.IDS, self.IDS)[0], [])                 # never emptied


class MigrationTests(unittest.TestCase):
    def test_old_merge_log_gets_round_column(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "old.db")
            con = sqlite3.connect(path)
            con.execute("CREATE TABLE merge_log(id INTEGER PRIMARY KEY AUTOINCREMENT, run_at TEXT, a TEXT, b TEXT, "
                        "a_size INTEGER, b_size INTEGER, centroid_similarity REAL, is_same_problem INTEGER, "
                        "merged_canonical_pain TEXT, reason TEXT, confidence REAL, note TEXT)")
            con.execute("INSERT INTO merge_log(a, b) VALUES ('x', 'y')")
            con.commit()
            con.close()
            db = Database(path)
            self.assertEqual(db.query("SELECT a, round FROM merge_log"), [{"a": "x", "round": None}])
            Database(path)   # opening again is a no-op


class ShortlistTests(unittest.TestCase):
    CANDS = [{"cluster_id": f"C{r}", "rank": r, "profile_similarity": sim}
             for r, sim in [(1, 0.10), (2, 0.90), (3, 0.80), (4, 0.95), (5, 0.20)]]

    def test_evidence_top_keeps_strongest_pains_regardless_of_similarity(self):
        out = select_shortlist(self.CANDS, evidence_top=3, llm_top=2)
        self.assertEqual([c["cluster_id"] for c in out], ["C1", "C2", "C3"])   # C1 kept despite 0.10

    def test_zero_falls_back_to_embedding_prefilter(self):
        out = select_shortlist(self.CANDS, evidence_top=0, llm_top=2)
        self.assertEqual([c["cluster_id"] for c in out], ["C4", "C2"])         # C1 would be dropped


class CitationTests(unittest.TestCase):
    BLOCK = profile_block("Skills: Python, 2 years, built Flask web apps\nHours per week: 10.0", 80.0)

    def test_whole_and_joined_citations(self):
        self.assertTrue(cited_ok(self.BLOCK, "Python, 2 years, built Flask web apps"))
        self.assertFalse(cited_ok(self.BLOCK, "10"))            # bare number proves nothing
        self.assertFalse(cited_ok(self.BLOCK, "Python, 10"))    # every joined part must be meaningful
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


class ExtrasTests(unittest.TestCase):
    """Idea versions, profile edits, duplicate filter, collection log."""

    def setUp(self):
        from sv.db import Database
        self.db = Database(":memory:")

    def test_idea_versions(self):
        from sv.m1_idea import latest_idea, list_ideas, save_idea
        a = save_idea(self.db, {"problem": "rent splitting is tedious", "solution": ""})
        self.assertEqual((a["version"], a["solution"], a["missing"]), (1, None, ["target_customer", "solution"]))
        b = save_idea(self.db, {"solution": "Telegram bot"})
        self.assertEqual((b["version"], b["problem"]), (2, "rent splitting is tedious"))
        self.assertEqual(save_idea(self.db, {"solution": "Telegram bot"})["version"], 2)
        self.assertEqual(latest_idea(self.db)["version"], 2)
        self.assertEqual(len(list_ideas(self.db)), 2)

    def test_profile_parse_value(self):
        from sv.m1_profile import parse_value
        self.assertEqual(parse_value("budget_sgd", "300"), 300.0)
        self.assertEqual(parse_value("skills", "Python, 2 years; React"), ["Python, 2 years", "React"])
        self.assertIsNone(parse_value("location", "unknown"))
        self.assertEqual(parse_value("network", ""), [])

    def test_duplicate_ids(self):
        from sv.m2_collect import RawPost, save_posts
        from sv.m2_extract import duplicate_ids
        t = "Splitting bills with flatmates is a pain every single month for us."
        save_posts(self.db, [RawPost("a1", "hn", "u1", t, None, ""),
                             RawPost("b2", "hn", "u2", "  " + t.upper() + " ", None, ""),
                             RawPost("c3", "hn", "u3", t + " Different.", None, "")])
        self.assertEqual(duplicate_ids(self.db), {"b2": "a1"})

    def test_collect_log_in_traceability(self):
        from sv.m2_collect import record_run
        from sv.report import traceability
        record_run(self.db, "reddit", "r/singapore", 0, "credentials missing")
        record_run(self.db, "hackernews", "split bills", 40, "")
        fails = traceability(self.db)["collection_failures"]
        self.assertEqual([(f["source"], f["error"]) for f in fails], [("reddit", "credentials missing")])


class CitationRetryTests(unittest.TestCase):
    """M4: a paraphrased profile citation gets one retry instead of zeroing the founder fit."""
    PROFILE = "Skills: Python for 3 years, built two Flask web apps\nBudget (SGD): 1000.0\nHours per week: 10.0"
    CLUSTER = {"canonical_pain": "Chasing late invoices takes hours", "n_authors": 47, "n_platforms": 4}

    @staticmethod
    def answer(cite):
        dim = lambda c: {"score": 4, "cited_from_profile": c, "reasoning": "r"}  # noqa: E731
        return {"mvp_proposal": {"form_factor": "web_app", "description": "d", "native_required_reason": ""},
                "estimated_build_hours": 40, "skills": dim(cite["skills"]), "budget": dim(cite["budget"]),
                "time": dim(cite["time"]), "channel": {"score": 0, "cited_from_profile": "", "reasoning": "r"},
                "missing": []}

    def run_with(self, first, second):
        from sv.m4_fit import assess
        from sv.schemas import FitAssessment
        calls = []

        class Stub:
            def json(_, schema, system, user, **kw):
                calls.append(kw.get("purpose"))
                return FitAssessment(**self.answer(first if len(calls) == 1 else second))
        return assess(Stub(), self.PROFILE, self.CLUSTER, avail=80), calls

    def test_paraphrase_retried_and_exact_answer_kept(self):
        para = {"skills": "Founder has 3 years Python experience.", "budget": "Budget is SGD 1000.",
                "time": "Available build time is 80 hours."}
        exact = {"skills": "Python for 3 years, built two Flask web apps", "budget": "Budget (SGD): 1000.0",
                 "time": "Hours per week: 10.0"}
        out, calls = self.run_with(para, exact)
        self.assertEqual(calls, ["m4_fit", "m4_fit_retry"])
        self.assertEqual(out["citation_resets"], [])
        self.assertEqual(out["fit_score"], 0.75)

    def test_no_retry_when_citations_are_exact_and_worse_retry_ignored(self):
        exact = {"skills": "Python for 3 years", "budget": "Budget (SGD): 1000.0", "time": "Hours per week: 10.0"}
        out, calls = self.run_with(exact, exact)
        self.assertEqual(calls, ["m4_fit"])
        half = dict(exact, skills="knows Rust")
        worse = {"skills": "knows Rust", "budget": "about a thousand", "time": "lots of time"}
        out, calls = self.run_with(half, worse)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(out["citation_resets"]), 1)      # first answer kept: fewer resets
