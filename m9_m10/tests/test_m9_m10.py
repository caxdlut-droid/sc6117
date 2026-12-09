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


    def test_hero_combines_photo_with_sourced_quotes_and_visitor_summary(self):
        report = {**REPORT, "traceability": {"raw_posts": 23}}
        content = m9_m10.generate(FakeLLM(LANDING), "landing", CONFIRMED, report)
        html = m9_m10.render_landing(content, report, "sample", generated_hero_url="/image.jpg")
        self.assertIn('src="/image.jpg"', html)
        self.assertNotIn('class="featured-quotes"', html)
        self.assertIn('<q>I track bills by hand</q>', html)
        self.assertNotIn("Read original feedback", html)
        self.assertNotIn("<summary>Sources", html)
        self.assertIn('class="problem-response"', html)
        self.assertIn("https://x/1", html)
        self.assertIn("Who it’s for", html)
        self.assertIn("What you can try", html)
        self.assertNotIn("source platforms quoted", html)
        self.assertNotIn("competitors reviewed", html)
        self.assertNotIn("What we’re validating", html)
        self.assertIn('href="#problem"', html)
        self.assertIn("What people are saying today", html)
        self.assertIn("A better way with HallSplit", html)
        self.assertLess(html.index('id="problem"'), html.index('id="approach"'))
        self.assertLess(html.index('id="approach"'), html.index('id="pricing"'))
        self.assertNotIn("made_up", html)

    def test_full_quote_and_specific_response_share_one_pain_card(self):
        from copy import deepcopy

        report = deepcopy(REPORT)
        quote = "I track bills by hand. " * 12 + "<full ending>"
        report["pains"][0]["score"]["evidence"][0]["quote"] = quote
        content = m9_m10.generate(FakeLLM(LANDING), "landing", CONFIRMED, report)
        content["problem_points"][0]["response"] = "Record each payment in the shared ledger."
        page = m9_m10.render_landing(content, report, "sample")
        first = page.split('<li class="pain-card">', 2)[1]
        self.assertIn(quote.replace("<", "&lt;").replace(">", "&gt;"), first)
        self.assertIn("Record each payment in the shared ledger.", first)
        self.assertNotIn("<details", first)

    def test_summary_uses_only_gaps_matched_to_current_idea(self):
        report = {**REPORT, "pains": [
            {"fit": {"cluster_id": "other", "idea_relation": "unrelated"},
             "competitor_scan": {"gaps": [{"gap": "Unrelated claim"}]}},
            {"fit": {"cluster_id": "C1", "matches_idea": True},
             "competitor_scan": {"gaps": [{"gap": "See an itemized balance", "source_url": "https://x.test/review"}]}},
        ]}
        content = m9_m10.generate(FakeLLM(LANDING), "landing", CONFIRMED, report)
        html = m9_m10.render_landing(content, report, "sample")
        self.assertIn("What we’re validating", html)
        self.assertIn("See an itemized balance", html)
        self.assertIn('href="https://x.test/review"', html)
        self.assertNotIn("Unrelated claim", html)

    def test_storefront_fields_are_optional_validated_and_escaped(self):
        c = m9_m10.generate(FakeLLM(LANDING), "landing", CONFIRMED, REPORT)
        bare = m9_m10.render_landing(c, REPORT, "gen_1")
        self.assertNotIn('class="announcement"', bare)
        self.assertNotIn('class="product-gallery"', bare)
        options = {
            "announcement": "Welcome <script>",
            "breadcrumbs": [{"label": "Collection", "url": "https://store.example/collection"}],
            "images": [{"url": "https://store.example/ring.jpg", "alt": 'Ring "detail"'}],
            "product_action": {"label": "View ring", "url": "https://store.example/ring"},
            "offer": {"description": "First-order 8% offer", "code": "FIRST8"},
            "differentiation": "Made to order",
            "faq": [{"question": "What is the fit?", "answer": "See the sizing guide."}],
        }
        updated = m9_m10.validate_edit("landing", dict(c, page_options=options), REPORT)
        page = m9_m10.render_landing(updated, REPORT, "gen_1")
        self.assertLess(page.index('class="announcement"'), page.index('class="landing-nav"'))
        for text in ('aria-label="Breadcrumb"', 'Ring &quot;detail&quot;', 'id="copy-offer"',
                     'Welcome &lt;script&gt;', 'https://store.example/ring', 'Made to order', 'What is the fit?'):
            self.assertIn(text, page)
        with self.assertRaises(ValidationError):
            m9_m10.validate_edit("landing", dict(c, page_options={
                "product_action": {"label": "Unsafe", "url": "javascript:alert(1)"}}), REPORT)


class PitchTests(unittest.TestCase):
    def test_generate_orders_slides_and_marks_uncited_numbers(self):
        c = m9_m10.generate(FakeLLM(PITCH), "pitch", CONFIRMED, REPORT)
        self.assertEqual([s["key"] for s in c["slides"]], list(m9_m10.SLIDE_ORDER))
        by = {s["key"]: s for s in c["slides"]}
        self.assertTrue(by["customer"]["bullets"][0]["is_assumption"])        # "300" without a source
        self.assertFalse(by["problem"]["bullets"][0]["is_assumption"])        # cited
        self.assertEqual(by["competition"]["bullets"][0]["evidence_ids"], [])  # invented id removed
        deck = m9_m10.render_pitch(c, REPORT)
        self.assertEqual(deck.count('class="slide'), 3)
        self.assertIn("Full screen", deck)
        self.assertNotIn("<script>alert(1)</script>", deck)                 # quotes are escaped too

    def test_brave_deck_renders_report_charts_and_zero_hour_bounds(self):
        from copy import deepcopy

        report = deepcopy(REPORT)
        p = report["pains"][0]
        p["fit"].update(estimated_build_hours=0, available_hours=0)
        p["score"]["payment_breakdown"] = {"already_paying": 2, "none": 3}
        p["competitor_scan"] = {"matrix": {"feature_columns": ["Export"], "rows": [
            {"name": "Ledger", "price": "$5", "features": {"Export": True}},
        ]}}
        html = m9_m10.render_pitch(PITCH, report)
        self.assertEqual(html.count('class="slide page'), 3)
        for part in ('class="bars"', 'class="mx"', 'class="hrs"', 'class="stack"', 'Ledger', 'MVP 0 h'):
            self.assertIn(part, html)

    def test_missing_slides_are_reported_and_unknown_kind_refused(self):
        partial = {"title": "t", "slides": PITCH["slides"][:2]}
        c = m9_m10.generate(FakeLLM(partial), "pitch", CONFIRMED, REPORT)
        self.assertTrue(any("missing slide" in x for x in c["checks"]))
        with self.assertRaises(ValueError):
            m9_m10.generate(FakeLLM(PITCH), "advice", CONFIRMED, REPORT)


class AdaptiveGenerationTests(unittest.TestCase):
    def test_distinct_styles_and_drafts_for_sparse_reports(self):
        samples = [
            ("Flatmates", "split shared bills", "shared ledger", "community"),
            ("Small businesses", "manual inventory", "workflow dashboard", "operations"),
            ("Dispatchers", "delivery delays", "fleet planning", "field"),
            ("Independent readers", "lost bookmarks", "reading list", "studio"),
        ]
        for customer, problem, solution, style in samples:
            with self.subTest(customer=customer):
                idea = dict(target_customer=customer, problem=problem, solution=solution)
                report = {"idea": idea, "pains": None, "idea_check": {"nearest": None}}
                confirmed = {"idea": idea, "idea_version": 1}
                self.assertEqual(m9_m10.choose_style(report)[0], style)
                landing = m9_m10.generate_draft("landing", confirmed, report)
                self.assertIn(solution, m9_m10.render_landing(landing, report, "gen_new"))
                pitch = m9_m10.generate(FakeLLM({"title": "", "slides": []}), "pitch", confirmed, report)
                html = m9_m10.render_pitch(pitch, report)
                self.assertIn(customer, html)
                self.assertEqual(html.count('class="slide'), 3)

    def test_style_uses_report_when_idea_is_generic(self):
        report = {"pains": [{"fit": {"canonical_pain": "Manual handoffs"},
                             "score": {"evidence": [{"quote": "Our warehouse loses delivery updates"}]},
                             "competitor_scan": {"matrix": {"rows": [{"category": "logistics"}]}}}]}
        self.assertEqual(m9_m10.choose_style(report)[0], "field")

    def test_report_mvp_changes_landing_composition_for_the_same_idea(self):
        idea = {"target_customer": "local teams", "problem": "Missed updates", "solution": "A shared tool"}
        confirmed = {"idea": idea, "idea_version": 1}
        examples = (
            ("Inventory dashboard", "operations", "workflow-hero", "Segoe UI"),
            ("Neighborhood community marketplace", "community", "service-hero", "Trebuchet MS"),
            ("Timestamped inspection checklist", "studio", "editorial-method", "Georgia"),
            ("Warehouse logistics tracker", "field", "field-hero", "Arial Narrow"),
        )
        for mvp_text, style, composition, font in examples:
            with self.subTest(style=style):
                report = {"idea": idea, "pains": [
                    {"fit": {"cluster_id": "wrong", "idea_relation": "unrelated",
                             "mvp_proposal": {"description": "Enterprise dashboard automation"}}},
                    {"fit": {"cluster_id": "right", "matches_idea": True,
                             "mvp_proposal": {"description": mvp_text}}},
                ]}
                draft = m9_m10.generate_draft("landing", confirmed, report)
                self.assertEqual(m9_m10.choose_style(report)[0], style)
                self.assertIn("M4", m9_m10.choose_style(report)[2])
                rendered = m9_m10.render_landing(draft, report, "example")
                self.assertIn(composition + '"', rendered)
                self.assertNotIn('class="art ', rendered)
                with_photo = m9_m10.render_landing(draft, report, "example", generated_hero_url="/image.jpg")
                self.assertIn('class="editorial-image"', with_photo)
                self.assertIn('src="/image.jpg"', with_photo)
                self.assertIn(f"--display:{font},", rendered)

    def test_ci_landing_selects_its_own_palette_without_changing_pitch(self):
        from m9_m10.style import style_css

        report = {"idea": {"problem": "Flaky tests block merges", "solution": "Find tests from CI history"}}
        self.assertIn("--bg:#101124", style_css(report, landing=True))
        self.assertNotIn("--bg:#101124", style_css(report))

    def test_thin_pitch_gets_report_support_without_inventing_market_metrics(self):
        from copy import deepcopy

        report = deepcopy(REPORT)
        pain = report["pains"][0]
        pain["fit"].update(estimated_build_hours=70, available_hours=80)
        pain["score"].update(total_authors=40, n_platforms=2, payment_breakdown={"stated_wtp": 2, "none": 3})
        pain["competitor_scan"] = {"matrix": {"rows": [{
            "name": "Ledger", "category": "direct", "price": "$99", "price_verified": False,
            "source_url": "https://example.com/pricing",
        }]}}
        pitch = m9_m10.generate(FakeLLM({"title": "HallSplit", "slides": []}), "pitch", CONFIRMED, report)
        slides = {s["key"]: s for s in pitch["slides"]}
        self.assertIn("5 / 40", str(slides["problem"]))
        self.assertIn("2 stated willingness", str(slides["customer"]))
        self.assertIn("70 hours needed versus 80", str(slides["founder_fit"]))
        self.assertNotIn("$99", str(slides["competition"]))
        self.assertIn("https://example.com/pricing", m9_m10.render_pitch(pitch, report))
        named = {"title": "HallSplit", "slides": [
            slide("competition", "Ledger", ["C1-competitor-1"]),
        ]}
        pitch = m9_m10.generate(FakeLLM(named), "pitch", CONFIRMED, report)
        competition = next(item for item in pitch["slides"] if item["key"] == "competition")
        self.assertEqual(len(competition["bullets"]), 1)
        self.assertIn("price: unverified", competition["bullets"][0]["text"])

    def test_unsafe_source_is_displayed_without_a_link(self):
        idx = {"bad": {"quote": "Feedback", "source_url": "javascript:alert(1)", "platform": "web"}}
        rendered = sources_html(["bad", "unknown"], idx)
        self.assertIn("Sources (1)", rendered)
        self.assertNotIn("href=", rendered)


if __name__ == "__main__":
    unittest.main()
