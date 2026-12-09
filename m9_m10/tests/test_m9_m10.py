"""M9 / M10 on their own: a small report snapshot, a fake model, no network.
Run from m9_m10/:  uv run python -m unittest discover -s tests -v"""
import re
import unittest

from pydantic import ValidationError

import m9_m10
from m9_m10.common import clean_points, sources_html

REPORT = {
    "idea": {"target_customer": "flatmates", "problem": "splitting bills", "solution": "web app", "version": 2},
    "profile": {"profile_text": "Skills: Python"},
    "idea_check": {"verdict": "supported", "matched_authors": 5,
                   "nearest": [{"cluster_id": "C9", "canonical_pain": "other pain", "n_authors": 3,
                                "relation": "related", "flags": ["low_evidence"]}]},
    "pains": [{"fit": {"cluster_id": "C1", "canonical_pain": "bills are tedious", "flags": ["stale"]},
               "score": {"n_authors": 5, "evidence": [
                   {"item_id": "i1", "quote": "I track bills by hand", "source_url": "https://x/1", "platform": "reddit"},
                   {"item_id": "i2", "quote": "<script>alert(1)</script>", "source_url": "https://x/2", "platform": "hn"}]}}],
}
CONFIRMED = {"idea_version": 2, "idea": REPORT["idea"]}


class FakeLLM:
    def __init__(self, answer):
        self.answer, self.calls = answer, []

    def json(self, schema, system, user, purpose=""):
        self.calls.append((purpose, system, user))
        return schema.model_validate(self.answer)


LANDING = {"product_name": "HallSplit", "headline": "Split bills <b>fast</b>", "subheadline": "For flatmates.",
           "problem_points": [{"text": "Tracking by hand is tedious", "evidence_ids": ["i1", "i1", "made_up"]},
                              {"text": "Nobody knows who paid", "evidence_ids": ["nope"]}],
           "solution": "A web app.",
           "features": [{"title": f"F{k}", "description": "d"} for k in range(4)],
           "pricing": {"text": "S$3 one-time", "is_assumption": False},
           "cta_text": "Join", "signup_question": "Why?"}


def slide(key, text, ids, assumption=False):
    return {"key": key, "title": key, "speaker_note": "n",
            "bullets": [{"text": text, "evidence_ids": ids, "is_assumption": assumption}]}


PITCH = {"title": "HallSplit", "slides": [
    slide("solution", "A web ledger", []), slide("problem", "5 authors track bills by hand", ["C1", "i1"]),
    slide("customer", "300 hall residents", []), slide("competition", "SplitPal", ["zzz"]),
    slide("founder_fit", "Flask apps", [], True), slide("next_steps", "One-week waitlist", [], True)]}


class CitationTests(unittest.TestCase):
    def test_brief_brackets_only_item_ids_and_clusters_are_citable(self):
        self.assertEqual(re.findall(r"\[([^\]]+)\]", m9_m10.report_brief(REPORT)), ["i1", "i2"])
        idx = m9_m10.evidence_index(REPORT)
        self.assertEqual(sorted(idx), ["C1", "C9", "i1", "i2"])
        pts, dropped = clean_points([{"text": "t", "evidence_ids": ["C1", "i1", "C77"]}], idx)
        self.assertEqual((pts[0]["evidence_ids"], dropped), (["C1", "i1"], 1))
        self.assertIn("5 authors", sources_html(["C1"], idx))


class LandingTests(unittest.TestCase):
    def test_generate_checks_and_renders(self):
        llm = FakeLLM(LANDING)
        c = m9_m10.generate(llm, "landing", CONFIRMED, REPORT)
        self.assertEqual(llm.calls[0][0], "m9_landing")
        self.assertIn("CONFIRMED IDEA (version 2)", llm.calls[0][2])
        self.assertTrue(c["pricing"]["is_assumption"])                    # always an assumption
        self.assertEqual(len(c["features"]), 3)
        self.assertEqual(c["problem_points"][0]["evidence_ids"], ["i1"])  # duplicate and invented id removed
        self.assertTrue(c["problem_points"][1]["unverified"])
        self.assertEqual(len(c["checks"]), 2)
        page = m9_m10.render_landing(c, REPORT, "gen_1")
        self.assertIn("Split bills &lt;b&gt;fast&lt;/b&gt;", page)         # model text is escaped
        self.assertIn("/api/generations/gen_1/signups", page)
        self.assertIn("to be verified", page)
        self.assertIn("assumption, not yet validated", page)

    def test_edit_uses_the_same_schema_and_checks(self):
        c = m9_m10.generate(FakeLLM(LANDING), "landing", CONFIRMED, REPORT)
        edited = m9_m10.validate_edit("landing", dict(c, headline="New"), REPORT)
        self.assertEqual(edited["headline"], "New")
        self.assertTrue(edited["pricing"]["is_assumption"])
        with self.assertRaises(ValidationError):
            m9_m10.validate_edit("landing", {"headline": "only"}, REPORT)


class PitchTests(unittest.TestCase):
    def test_generate_orders_slides_and_marks_uncited_numbers(self):
        c = m9_m10.generate(FakeLLM(PITCH), "pitch", CONFIRMED, REPORT)
        self.assertEqual([s["key"] for s in c["slides"]], list(m9_m10.SLIDE_ORDER))
        by = {s["key"]: s for s in c["slides"]}
        self.assertTrue(by["customer"]["bullets"][0]["is_assumption"])        # "300" without a source
        self.assertFalse(by["problem"]["bullets"][0]["is_assumption"])        # cited
        self.assertEqual(by["competition"]["bullets"][0]["evidence_ids"], [])  # invented id removed
        deck = m9_m10.render_pitch(c, REPORT)
        self.assertEqual(deck.count('class="slide'), 3)                     # investor deck: 3 slides
        self.assertIn("Full screen", deck)
        self.assertNotIn("<script>alert(1)</script>", deck)                 # quotes are escaped too

    def test_missing_slides_are_reported_and_unknown_kind_refused(self):
        partial = {"title": "t", "slides": PITCH["slides"][:2]}
        c = m9_m10.generate(FakeLLM(partial), "pitch", CONFIRMED, REPORT)
        self.assertTrue(any("missing slide" in x for x in c["checks"]))
        with self.assertRaises(ValueError):
            m9_m10.generate(FakeLLM(PITCH), "advice", CONFIRMED, REPORT)


    def test_charts_use_report_numbers(self):
        rep = {**REPORT, "traceability": {"raw_posts": 900, "status": {"accepted": 800}},
               "pains": [{"fit": {"cluster_id": "C1", "canonical_pain": "bills are tedious", "matches_idea": True,
                                  "dimensions": {"skills": {"score": 4}, "time": {"score": 2}},
                                  "estimated_build_hours": 90, "available_hours": 80},
                          "score": {"n_authors": 37, "total_authors": 400, "n_platforms": 2,
                                    "payment_breakdown": {"already_paying": 1, "stated_wtp": 2, "indirect": 3, "none": 31},
                                    "evidence": REPORT["pains"][0]["score"]["evidence"]},
                          "competitor_scan": {"matrix": {"feature_columns": ["Receipts"], "rows": [
                              {"name": "SplitPal", "category": "direct", "price": "$5/mo", "features": {"Receipts": True}}]},
                              "gaps": [{"gap": "No one-time price", "quote": "subs only", "competitor": "SplitPal"}]}}]}
        deck = m9_m10.render_pitch(m9_m10.generate(FakeLLM(PITCH), "pitch", CONFIRMED, rep), rep)
        for text in (">37<", "9.2% of 400 authors", ">900<", ">800<", "Say they would pay <b>2</b>",
                     "6 of 37 show paying", "SplitPal", "$5/mo", "No one-time price", "2/4", "MVP 90 h", "est over"):
            self.assertIn(text, deck)
        self.assertIn("founder to set", deck)                                  # the ask is never invented


class PreviewFreshnessTests(unittest.TestCase):
    """Both pages carry the script that swaps an outdated preview for the current idea's page."""

    def test_pages_check_the_current_confirmation(self):
        land = m9_m10.render_landing(m9_m10.generate(FakeLLM(LANDING), "landing", CONFIRMED, REPORT), REPORT, "gen_1")
        deck = m9_m10.render_pitch(m9_m10.generate(FakeLLM(PITCH), "pitch", CONFIRMED, REPORT), REPORT)
        for page in (land, deck):
            self.assertEqual(page.count("location.replace("), 1)   # script present once
            self.assertIn("confirmed_id", page)
            self.assertIn("/api/generations", page)
        self.assertEqual(deck.count('class="slide'), 3)       # the script adds no slides


if __name__ == "__main__":
    unittest.main()
