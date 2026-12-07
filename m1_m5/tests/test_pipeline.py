"""End-to-end M1 -> M5 run with a fake DeepSeek client and fake web/app-store functions.
Checks the guardrails fire: fabricated quotes are dropped, unsupported fit citations are
reset, unverifiable prices become 'unknown', fake review quotes are not reported as gaps.
All posts below are synthetic test fixtures, not evidence."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from sv import m5_competitors as m5
from sv.config import Settings
from sv.db import Database
from sv.embed import Embedder
from sv.llm import LLM
from sv.m1_profile import run_interview
from sv.m2_cluster import run_clustering
from sv.m2_collect import RawPost, save_posts
from sv.m2_extract import run_extraction
from sv.m3_score import classify_subjects, load_scores, run_annotation, run_scoring
from sv.m4_fit import run_fit
from sv.m5_competitors import run_competitors
from sv.m1_idea import idea_check
from sv.pipeline import report_json, set_idea, validate
from sv.report import build_report, traceability

EXPENSE = [
    "I hate tracking shared expenses with my flatmates, we keep a messy spreadsheet every month.",
    "Splitting rent and utility bills with roommates is so annoying, I end up doing it manually in a spreadsheet.",
    "Tracking who owes what for groceries with flatmates is a nightmare, I would pay for an app that does it.",
    "Our hostel group always argues about shared bills, I do the expense split by hand every week.",
    "Shared expenses with housemates are painful to track, we switched apps twice and still use a spreadsheet.",
]
TUTOR = [
    "Finding a reliable math tutor for my kid in Singapore is frustrating, agencies never reply.",
    "Tuition agency fees are too expensive and the tutors they send cancel all the time.",
]


def posts():
    out = []
    for i, t in enumerate(EXPENSE):
        out.append(RawPost(f"reddit_t3_e{i}", "reddit" if i % 2 else "hackernews", f"https://example.org/e{i}",
                           t, "2026-09-01T00:00:00+00:00", f"sha256:author{i}", None, "split bills"))
    for i, t in enumerate(TUTOR):
        out.append(RawPost(f"hn_t{i}", "hackernews", f"https://example.org/t{i}", t,
                           "2026-06-01T00:00:00+00:00", f"sha256:tutor{i}", None, "tutor"))
    out.append(RawPost("hn_ad", "hackernews", "https://example.org/ad",
                       "Announcing our new budgeting app launch with great features for everyone today!",
                       "2026-09-01T00:00:00+00:00", "sha256:ad", None, "budget"))
    # exact copy of e0 posted elsewhere: must be counted once
    out.append(RawPost("zz_copy", "hackernews", "https://example.org/copy", EXPENSE[0],
                       "2026-09-01T00:00:00+00:00", "sha256:copier", None, "split bills"))
    out.append(RawPost("hn_fab", "hackernews", "https://example.org/fab",
                       "My bank app keeps logging me out and it is getting on my nerves every single day.",
                       "2026-09-01T00:00:00+00:00", "sha256:fab", None, "bank"))
    return out


def post_text(user: str) -> str:
    m = re.search(r'Post text:\n"""\n(.*)\n"""', user, re.S)
    return m.group(1) if m else ""


class FakeDeepSeek:
    """Answers each system prompt like a cooperative model would, with a few planted mistakes."""

    def __init__(self):
        self.calls = 0
        self.product_words: tuple[str, ...] = ()     # clusters whose pain contains one -> subject "product"
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.calls += 1
        system, user = kw["messages"][0]["content"], kw["messages"][1]["content"]
        out = self.route(system, user)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(out)))],
                               usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20))

    def route(self, system, user):
        if system.startswith("You build a founder profile"):
            full = "12 hours" in user
            return {"interests": ["personal finance"], "skills": ["Python, 3 years, built Flask web apps"],
                    "budget_sgd": 800 if full else None, "hours_per_week": 12 if full else None,
                    "network": ["NTU hall residents"] if full else [], "location": "Singapore",
                    "vague_fields": [], "follow_up_questions": []}
        if system.startswith("You record a founder's startup idea"):
            return {"target_customer": "flatmates sharing a flat", "problem": None,
                    "solution": "a web app that splits shared bills",
                    "follow_up_questions": ["What exactly goes wrong today?"]}
        if system.startswith("You check which validated pain-point clusters"):
            rows = re.findall(r"^\[(C\d+)\] (.*)$", user.split("CLUSTERS\n", 1)[1], re.M)
            return {"matches": [{"cluster_id": cid, "reason": "r",
                                 "relation": "same_problem" if "expense" in pain.lower() else "unrelated"}
                                for cid, pain in rows] + [{"cluster_id": "C999", "relation": "same_problem",
                                                            "reason": "invented id"}]}
        if system.startswith("You sort pain-point clusters"):
            rows = re.findall(r"^\[(C\d+)\] (.*)$", user, re.M)
            return {"items": [{"cluster_id": cid, "reason": "r",
                               "subject": "product" if any(w in pain.lower() for w in self.product_words) else "problem"}
                              for cid, pain in rows] + [{"cluster_id": "C999", "subject": "product",
                                                          "reason": "invented id"}]}
        if system.startswith("You are a fast noise filter"):
            return {"keep": "Announcing" not in user}
        if system.startswith("You are an evidence extractor"):
            text = post_text(user)
            if "bank app" in text:   # planted hallucination: quote not in the post
                return {"is_pain_point": True, "pain_summary": "Banking app logs users out",
                        "quote": "the bank app deleted all my savings", "pain_type": "reliability",
                        "target_user": "bank customers", "workaround_mentioned": None,
                        "willingness_to_pay_signal": "none", "confidence": 0.6}
            first = text.split(",")[0]
            expense = not re.search(r"tutor|Tuition", text)
            return {"is_pain_point": True,
                    "pain_summary": ("Tracking and splitting shared household expenses among flatmates is tedious"
                                     if expense else "Finding a reliable private tutor through agencies is hard"),
                    "quote": first, "pain_type": "time" if expense else "reliability",
                    "target_user": "flatmates" if expense else "parents", "workaround_mentioned": None,
                    "willingness_to_pay_signal": "implicit", "confidence": 0.9}
        if system.startswith("You label clusters"):
            assert "ONE specific failure or restriction" in system and "MAJORITY" in system
            ids = re.findall(r"\[([^\]]+)\]", user)
            return {"canonical_pain": re.sub(r"^\[[^\]]+\] ", "", user.splitlines()[0]),
                    "outlier_ids": ["invented_id"], "reason": f"{len(ids)} items share the problem"}
        if system.startswith("You annotate demand signals"):
            quote = user.split("Quote: ", 1)[1]
            emo = next((w for w in ("hate", "nightmare", "annoying", "painful") if w in quote), "")
            pay = next((w for w in ("would pay", "spreadsheet", "manually", "by hand") if w in quote), "")
            return {"emotion_intensity": 4 if emo else 3,           # 3 without evidence -> downgraded to 2
                    "emotion_evidence": emo, "payment_signal": "workaround" if pay else "none",
                    "payment_evidence": pay}
        if system.startswith("You are a strict taxonomy deduplicator"):
            a, b = user.split("\n\nCluster B\n")
            same = "expense" in a.lower() and "expense" in b.lower()
            return {"is_same_problem": same,
                    "merged_canonical_pain": "Tracking shared household expenses is tedious" if same else "",
                    "reason": "both describe tracking shared expenses" if same else "different problems",
                    "confidence": 0.9}
        if system.startswith("You are a pragmatic startup advisor"):
            assert "Reported by" in user and "Representative quotes" in user
            assert "Available build time: 96 hours" in user
            return {"mvp_proposal": {"form_factor": "pwa",
                                     "description": "A mobile-friendly web app that splits shared bills",
                                     "native_required_reason": ""},
                    "estimated_build_hours": 120,
                    "skills": {"score": 4, "cited_from_profile": "Python, 3 years, built Flask web apps",
                               "reasoning": "can build a web MVP"},
                    "budget": {"score": 3, "cited_from_profile": "Budget (SGD): 800", "reasoning": "enough"},
                    "time": {"score": 3, "cited_from_profile": "Hours per week: 12",      # 120 h > 96 h
                             "reasoning": "tight"},
                    "channel": {"score": 3, "cited_from_profile": "knows many landlords",  # not in profile
                                "reasoning": "made up"},
                    "missing": ["no mobile development experience"]}
        if system.startswith("Given a customer pain point"):
            return {"queries": ["split bills app", "shared expense tracker", "alternative to splitwise",
                                "bill splitting spreadsheet template", "how to split rent with flatmates"]}
        if system.startswith("You extract competitor facts"):
            assert "is_relevant_competitor" in system
            if "SubShare" in user:   # unrelated category: subscription manager
                return {"category": "direct", "is_relevant_competitor": False, "name": "SubShare",
                        "target_user": "anyone", "features": ["subscription reminders"], "pricing_quote": "",
                        "price_model": "unknown", "price": "not published"}
            if "TemplateHub" in user:
                return {"category": "indirect_substitute", "is_relevant_competitor": True,
                        "name": "TemplateHub", "target_user": "anyone",
                        "features": ["spreadsheet template"], "pricing_quote": "only $3 forever",  # not on page
                        "price_model": "one_time", "price": "$3"}
            if "SplitPal" in user:
                return {"category": "direct", "is_relevant_competitor": True,
                        "name": "SplitPal", "target_user": "flatmates",
                        "features": ["bill splitting", "reminders"], "pricing_quote": "S$4.98 per month",
                        "price_model": "subscription", "price": "S$4.98/month"}
            return {"category": "not_relevant", "is_relevant_competitor": False,
                    "name": "x", "target_user": "", "features": [],
                    "pricing_quote": "", "price_model": "unknown", "price": "not published"}
        if system.startswith("You normalise competitor feature lists"):
            return {"groups": [{"name": "Bill splitting", "raw_features": ["bill splitting", "Spreadsheet Template"]},
                               {"name": "Reminders", "raw_features": ["reminders", "invented feature"]},
                               {"name": "Invented only", "raw_features": ["teleportation"]}]}
        if system.startswith("You find unmet needs"):
            return {"gaps": [{"gap": "No support for recurring utility bills", "review_id": "play_r1",
                              "quote": "cannot set recurring utility bills"},
                             {"gap": "Invented gap", "review_id": "play_r2", "quote": "this text is not there"}]}
        raise AssertionError("unexpected prompt: " + system[:60])


def fake_web(monkey):
    monkey["web_search"] = lambda q, n=8: [{"href": "https://templatehub.example/budget", "title": "t"},
                                           {"href": "https://reddit.com/r/x", "title": "skip"}]
    monkey["fetch_page"] = lambda url, delay=1.0: (
        "TemplateHub bill splitting spreadsheet template. Download free.", [])
    monkey["store_search"] = lambda q, n=3: [{
        "store": "googleplay", "app_id": "com.splitpal", "url": "https://play.google.com/store/apps/details?id=com.splitpal",
        "snapshot": "SplitPal: split bills with flatmates, reminders. Premium S$4.98 per month."},
        {"store": "appstore", "app_id": "999", "url": "https://apps.apple.com/sg/app/id999",
         "snapshot": "SubShare: Subscription Manager. Track your subscriptions and renewals."}]
    monkey["store_low_reviews"] = lambda store, app_id, per_score=40: [
        {"review_id": "play_r1", "text": "Useless, I cannot set recurring utility bills at all.",
         "url": "https://play.google.com/store/apps/details?id=com.splitpal&reviewId=r1"},
        {"review_id": "play_r2", "text": "Crashes often.", "url": "https://play.google.com/x"}]


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Settings(db_path=str(Path(self.tmp.name) / "sv.db"), embed_backend="tfidf",
                          workers=2, cluster_method="agglomerative", agglo_distance=0.6, max_web_pages=2)
        self.db = Database(self.s.db_path)
        self.client = FakeDeepSeek()
        self.llm, self.emb = LLM(self.s, self.db, self.client), Embedder(self.s, self.db)
        self._orig = {k: getattr(m5, k) for k in ("web_search", "fetch_page", "store_search", "store_low_reviews")}
        patch = {}
        fake_web(patch)
        for k, v in patch.items():
            setattr(m5, k, v)

    def tearDown(self):
        for k, v in self._orig.items():
            setattr(m5, k, v)
        self.tmp.cleanup()

    def test_full_pipeline(self):
        # M1: thin first answer triggers follow-ups, second answer completes the profile
        answers = iter(["About 12 hours per week, S$800 budget, I live in NTU hall."] * 5)
        prof = run_interview(self.llm, self.emb, self.db, self.s, ask=lambda q: next(answers),
                             say=lambda m: None, first_answer="I like personal finance and know Python.")
        self.assertTrue(prof["complete"])
        self.assertEqual(prof["follow_up_rounds"], 1)

        # M2
        # M1 idea: free text fills only what was said; a later edit makes version 2
        v1 = set_idea(self.db, self.llm, text="I want to build a bill splitter for flatmates.")
        self.assertEqual((v1["version"], v1["problem"], v1["missing"]), (1, None, ["problem"]))
        self.assertEqual(v1["questions"], ["What exactly goes wrong today?"])
        v2 = set_idea(self.db, problem="Tracking and splitting shared household expenses among flatmates is tedious")
        self.assertEqual((v2["version"], v2["target_customer"], v2["missing"]), (2, "flatmates sharing a flat", []))
        self.assertEqual(set_idea(self.db, problem=v2["problem"])["version"], 2)   # no change, no new version

        self.assertEqual(save_posts(self.db, posts()), 10)
        stats = run_extraction(self.llm, self.db, self.s, "shared living")
        self.assertEqual(stats, {"accepted": 7, "screened_out": 1, "quote_not_in_source": 1, "duplicate": 1})
        # --redo reprocesses everything; all calls come from the cache
        calls = self.client.calls
        self.assertEqual(run_extraction(self.llm, self.db, self.s, "shared living", redo=True), stats)
        self.assertEqual(self.client.calls, calls)
        rec = json.loads(self.db.query("SELECT record FROM pain_items WHERE item_id='reddit_t3_e1'")[0]["record"])
        self.assertEqual(set(rec), {"item_id", "source_url", "platform", "post_date", "author_id_hash",
                                    "post_text_hash", "extraction", "quote_verified"})
        cl = run_clustering(self.llm, self.emb, self.db, self.s)
        self.assertEqual(cl["outliers_moved"], 0)            # invented outlier id ignored
        self.assertGreaterEqual(cl["multi_item_clusters"], 1)

        # M3
        ann = run_annotation(self.llm, self.db, self.s)
        self.assertEqual(ann["annotated"], 7)
        self.assertGreaterEqual(ann["downgraded"], 1)
        scored = run_scoring(self.db, self.s)
        top = scored[0]
        self.assertIn("flatmates", top["canonical_pain"].lower())
        self.assertEqual(top["n_authors"], 5)
        self.assertNotIn("low_evidence", top["flags"])
        self.assertTrue(0 <= top["evidence_score"] <= 100)
        self.assertEqual((top["total_authors"], top["author_share"]), (7, round(5 / 7, 4)))
        self.assertEqual(sum(top["payment_breakdown"].values()), 5)
        self.assertEqual(top["evidence"][0]["post_date"], "2026-09-01")

        rough = idea_check(self.emb, self.db, self.s)          # no LLM: similarity rule
        self.assertEqual(rough["method"], "embedding")
        chk = idea_check(self.emb, self.db, self.s, self.llm)
        self.assertEqual((chk["idea_version"], chk["method"]), (2, "llm"))
        self.assertNotIn("C999", chk["matched_cluster_ids"])  # invented id ignored
        self.assertIn(top["cluster_id"], chk["matched_cluster_ids"])
        self.assertEqual(chk["verdict"], "supported")

        # M4
        fits = run_fit(self.llm, self.emb, self.db, self.s)
        f = next(x for x in fits if x["cluster_id"] == top["cluster_id"])
        self.assertEqual(f["dimensions"]["channel"]["score"], 0)   # fabricated citation reset
        self.assertEqual(f["dimensions"]["time"]["score"], 2)      # 120 h estimate > 96 h available -> capped
        self.assertEqual((f["estimated_build_hours"], f["available_hours"], f["hours_gap"]), (120, 96.0, 24.0))
        self.assertEqual(f["mvp_proposal"]["form_factor"], "pwa")
        self.assertTrue(f["matches_idea"])
        self.assertEqual(f["solution_concept"], "A mobile-friendly web app that splits shared bills")
        self.assertEqual(len(f["adjustments"]), 2)
        self.assertEqual(f["fit_score"], round(9 / 16, 3))
        self.assertAlmostEqual(f["combined"], round(top["evidence_score"] * 9 / 16, 2))

        # M5
        scans = run_competitors(self.llm, self.db, self.s, top=1)
        scan = scans[0]
        self.assertEqual(scan["coverage"], "competitors_found")
        names = {r["name"]: r for r in scan["matrix"]["rows"]}
        # relevance guard: the subscription manager is kept out of table, matrix and counts
        self.assertNotIn("SubShare", names)
        self.assertEqual([x["name"] for x in scan["filtered_not_relevant"]], ["SubShare"])
        self.assertEqual(scan["n_direct"], 1)
        stored = [json.loads(r["data"])["name"] for r in self.db.query("SELECT data FROM competitors")]
        self.assertNotIn("SubShare", stored)
        self.assertTrue(names["SplitPal"]["price_verified"])
        self.assertFalse(names["TemplateHub"]["price_verified"])   # price not on page -> unknown
        self.assertEqual([g["review_id"] for g in scan["gaps"]], ["play_r1"])
        m = scan["matrix"]
        self.assertTrue(m["normalised"])
        self.assertEqual(m["feature_columns"], ["Bill splitting", "Reminders"])   # invented group dropped
        self.assertEqual(m["groups"][1]["raw_features"], ["reminders"])            # invented feature dropped
        self.assertTrue(names["TemplateHub"]["features"]["Bill splitting"])        # matched case-insensitively
        self.assertFalse(names["TemplateHub"]["features"]["Reminders"])

        # Report + traceability
        t = traceability(self.db)
        self.assertEqual(t["unsupported_quotes"], 1)
        self.assertEqual(t["m4_citation_resets"], len(fits))
        path = build_report(self.db, str(Path(self.tmp.name) / "report.md"))
        md = Path(path).read_text(encoding="utf-8")
        self.assertIn("SplitPal", md)
        self.assertIn("estimated 120 h vs available 96 h", md)
        self.assertIn("Filtered out as not serving this pain's core scenario: SubShare", md)
        self.assertIn("https://example.org/e", md)
        self.assertIn("Evidence check: `supported`", md)
        self.assertIn("(matches your idea)", md)
        self.assertIn("5 of 7 authors in the sample", md)
        self.assertIn("2026-09-01", md)
        self.assertIn("**Counter-evidence and gaps**", md)
        self.assertIn("1 direct competitor(s) already serve this pain: SplitPal", md)
        self.assertIn("Duplicate posts skipped (same text): 1", md)
        rj = report_json(self.db)
        self.assertEqual(rj["idea"]["version"], 2)
        self.assertTrue(rj["pains"][0]["counter_evidence"])
        json.dumps(rj)   # JSON-ready for the API

        # Re-running costs nothing: every call is cached
        calls = self.client.calls
        run_annotation(self.llm, self.db, self.s)
        run_fit(self.llm, self.emb, self.db, self.s)
        self.assertEqual(self.client.calls, calls)


    def _scored(self):
        answers = iter(["About 12 hours per week, S$800 budget, I live in NTU hall."] * 5)
        run_interview(self.llm, self.emb, self.db, self.s, ask=lambda q: next(answers),
                      say=lambda m: None, first_answer="I like personal finance and know Python.")
        set_idea(self.db, target_customer="flatmates sharing a flat", solution="a web app that splits shared bills",
                 problem="Tracking and splitting shared household expenses among flatmates is tedious")
        save_posts(self.db, posts())
        run_extraction(self.llm, self.db, self.s, "shared living")
        run_clustering(self.llm, self.emb, self.db, self.s)
        run_annotation(self.llm, self.db, self.s)
        return run_scoring(self.db, self.s)

    def test_product_complaints_ranked_after_the_users_own_problems(self):
        scored = self._scored()
        top = scored[0]                                   # the strongest cluster by evidence ...
        self.assertIn("expense", top["canonical_pain"].lower())
        self.client.product_words = ("expense",)         # ... is judged a complaint about one product
        res = classify_subjects(self.llm, self.db)
        self.assertEqual(res["product"], 1)              # invented id C999 ignored
        subj = {c["cluster_id"]: c["subject"] for c in load_scores(self.db)}
        self.assertEqual(subj[top["cluster_id"]], "product")
        self.assertEqual(load_scores(self.db)[0]["cluster_id"], top["cluster_id"])   # evidence rank unchanged

        idea_check(self.emb, self.db, self.s, self.llm)  # the product cluster states the idea's problem
        fits = run_fit(self.llm, self.emb, self.db, self.s)
        # it states the founder's idea with enough evidence: first, whatever its subject or fit
        self.assertEqual((fits[0]["cluster_id"], fits[0]["selected"]), (top["cluster_id"], True))

        self.db.execute("DELETE FROM meta WHERE key='idea_check'")
        fits = run_fit(self.llm, self.emb, self.db, self.s)
        self.assertEqual(fits[0]["subject"], "problem")  # otherwise the user's own problem comes first
        f = next(x for x in fits if x["cluster_id"] == top["cluster_id"])
        self.assertGreater(f["rank"], 1)
        self.assertFalse(f["selected"])                  # and the product complaint is only listed apart
        rj = report_json(self.db)
        self.assertNotIn(top["cluster_id"], [p["fit"]["cluster_id"] for p in rj["pains"]])
        self.assertEqual([c["cluster_id"] for c in rj["product_complaints"]], [top["cluster_id"]])
        self.assertTrue(rj["product_complaints"][0]["evidence"][0]["quote"])
        md = Path(build_report(self.db, str(Path(self.tmp.name) / "r.md"))).read_text(encoding="utf-8")
        self.assertIn("## Complaints about existing products", md)
        self.assertIn("https://example.org/e", md.split("## Complaints about existing products")[1])

    def test_only_pains_related_to_the_idea_are_listed(self):
        scored = self._scored()
        tutor = next(c for c in scored if "tutor" in c["canonical_pain"].lower())
        expense = next(c for c in scored if "expense" in c["canonical_pain"].lower())
        idea_check(self.emb, self.db, self.s, self.llm)            # tutoring: unrelated to the idea
        fits = {f["cluster_id"]: f for f in run_fit(self.llm, self.emb, self.db, self.s)}
        self.assertEqual(fits[tutor["cluster_id"]]["idea_relation"], "unrelated")
        self.assertFalse(fits[tutor["cluster_id"]]["selected"])   # not used to fill a slot
        self.assertTrue(fits[expense["cluster_id"]]["selected"])
        md = Path(build_report(self.db, str(Path(self.tmp.name) / "r.md"))).read_text(encoding="utf-8")
        self.assertIn("pains unrelated to the idea are left out", md)

        # nothing in the sample relates to the idea: the strongest pains are shown, and the report says so
        ic = self.db.get_json("meta", "key", "idea_check")
        self.db.put_json("meta", "key", "idea_check", {**ic, "matched_cluster_ids": [], "related_cluster_ids": []})
        fits = {f["cluster_id"]: f for f in run_fit(self.llm, self.emb, self.db, self.s)}
        self.assertTrue(fits[tutor["cluster_id"]]["selected"] and fits[expense["cluster_id"]]["selected"])
        md = Path(build_report(self.db, str(Path(self.tmp.name) / "r.md"))).read_text(encoding="utf-8")
        self.assertIn("nothing in the sample relates to the idea", md)

    def test_follow_up_questions_skip_complaints_about_one_app(self):
        from sv.m2_probe import evidence_summary
        scored = self._scored()
        expense = next(c for c in scored if "expense" in c["canonical_pain"].lower())
        self.client.product_words = ("expense",)
        classify_subjects(self.llm, self.db)
        text, ids = evidence_summary(self.db)
        self.assertNotIn(expense["cluster_id"], ids)              # the planner cannot aim a question at it
        self.assertIn("complaints about one existing app left out", text)

    def test_subject_defaults_to_problem_when_the_call_fails(self):
        self._scored()

        class Broken:
            def json(self, *a, **k):
                raise RuntimeError("API down")
        self.assertEqual(classify_subjects(Broken(), self.db)["product"], 0)
        self.assertTrue(all(c["subject"] == "problem" for c in load_scores(self.db)))
        self.assertEqual(report_json(self.db)["product_complaints"], [])

    def test_validate_reports_failed_stage(self):
        # no accepted items -> cluster stage fails, the run stops and says why
        out = validate(self.llm, self.emb, self.db, self.s, stages=("extract", "cluster", "score"))
        self.assertFalse(out["ok"])
        self.assertEqual([x["stage"] for x in out["stages"]], ["extract", "cluster"])
        self.assertIn("No accepted pain items", out["stages"][1]["error"])


if __name__ == "__main__":
    unittest.main()
