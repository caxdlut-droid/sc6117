"""End-to-end run of M1-M4, M9 and M10 against a FAKE OpenAI-compatible client
(no key, no network). Checks the provider layer (JSON mode, repair, fallback) and that
the guardrails drop fabricated citations, quotes and numbers."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sv.config import Settings  # noqa: E402
from sv.core.claims import Fact, check_claim, numbers_in  # noqa: E402
from sv.db import Database  # noqa: E402
from sv.llm import LLM, extract_json  # noqa: E402
from sv.schemas import PainScreen  # noqa: E402

POSTS = [
    ("p1", "reddit", "a1", "I hate splitting rent and utility bills with my flatmates in Excel, "
                           "it's so tedious every month. I would pay for an app that does it."),
    ("p2", "hackernews", "a2", "Splitting shared bills with roommates is annoying, we track it "
                               "manually in a spreadsheet and always argue about who paid."),
    ("p3", "reddit", "a3", "So frustrating to chase my housemates for their share of the "
                           "electricity bill. Looking for an alternative to Splitwise."),
]
PROFILE = {"interests": ["fintech"], "skills": ["Python, 2 years, built REST APIs"],
           "budget_sgd": 500, "hours_per_week": 10, "network": ["NUS hall residents"],
           "location": "Singapore", "vague_fields": [], "follow_up_questions": []}


def _schema_title(system: str) -> str:
    return json.loads(system.split("Include every property.\n", 1)[1])["title"]


def _post_text(user: str) -> str:
    m = re.search(r'"""\n(.*)\n"""', user, re.S)
    return m.group(1) if m else ""


def respond(system: str, user: str) -> dict:
    t = _schema_title(system)
    if t == "PainScreen":
        return {"is_complaint": True}
    if t == "PainExtraction":
        text = _post_text(user)
        quote = text[:60] if "electricity" not in text else "my housemates owe me money"  # fabricated
        return {"is_pain_point": True, "is_sarcasm": False, "is_one_off_event": False,
                "is_rant_only": False, "pain_summary": "Splitting shared household bills is tedious",
                "quote": quote, "pain_type": "time", "target_user": "flatmates",
                "workaround_mentioned": "spreadsheet", "willingness_to_pay_signal": "implicit",
                "confidence": 0.9}
    if t == "ClusterLabel":
        return {"canonical_pain": "Splitting shared household bills is tedious",
                "outlier_ids": ["not-an-id"], "reason": "same problem"}
    if t == "SignalAnnotation":
        q = re.search(r"Quote: (.*)", user).group(1)
        return {"emotion_intensity": 4, "emotion_evidence": q[:15],
                "payment_signal": "workaround", "payment_evidence": q[:20]}
    if t == "FitAssessment":
        d = lambda s, e: {"score": s, "profile_evidence": e, "reason": "r"}
        return {"skills": d(2, "Python, 2 years, built REST APIs"), "budget": d(1, "500"),
                "time": d(1, "Hours per week: 10"), "channel": d(2, "10k Instagram followers"),
                "missing": ["no mobile development experience"],
                "solution_concept": "A shared-bills app for flatmates",
                "mvp_test": "Concierge bill splitting for 5 flats"}
    if t == "LandingCopy":
        line = lambda text, ids: {"text": text, "fact_ids": ids}
        return {"product_name": "FlatSplit",
                "headline": line("Stop chasing flatmates for bill money", ["E1"]),
                "subheadline": line("Join 5000 happy students", ["H1"]),     # invented number
                "problem_points": [line("Splitting bills in Excel is tedious", ["E1"]),
                                   line("Everyone argues about who paid", ["Z9"]),  # fake id
                                   line("3 authors describe this", ["M1"])],
                "solution_points": [line("Automatic monthly bill split", ["H1"]),
                                    line("Saves 4 hours a month", ["H1"])],          # invented
                "price_options": [{"label": "Free", "price_sgd": None, "period": "free",
                                   "description": "1 household"},
                                  {"label": "Plus", "price_sgd": 2.5, "period": "month",
                                   "description": "<script>alert(1)</script>"}],
                "price_rationale": line("Prices are a first guess", []),
                "cta": "Join the early list"}
    if t == "PitchDeck":
        c = lambda text, ids: {"text": text, "fact_ids": ids}
        return {"company_name": "FlatSplit", "one_liner": c("Bills for flatmates, without the chasing", ["H1", "M1"]),
                "slides": [
                    {"key": "problem", "title": "Problem", "claims": [
                        c("Flatmates find bill splitting tedious", ["E1"]),
                        c("40% of students struggle with this", ["E1"])]},   # invented number
                    {"key": "evidence", "title": "Evidence", "claims": [
                        c("3 independent authors describe this problem", ["M1"]),
                        c("Huge market demand", [])]},                        # no fact -> dropped
                    {"key": "solution", "title": "Solution", "claims": [
                        c("We will build a shared-bills app", [])]},          # hypothesis kept
                    {"key": "why_us", "title": "Why us", "claims": [c("Founder knows Python", ["F2"])]},
                    {"key": "traction", "title": "Traction", "claims": [c("Strong early traction", [])]},
                ]}
    raise AssertionError(f"unexpected schema {t}")


class FakeChat:
    def __init__(self, reject_json_mode=False, bad_first=False):
        self.calls, self.reject, self.bad_first = [], reject_json_mode, bad_first

    def create(self, model, messages, **kw):
        self.calls.append(kw)
        if self.reject and "response_format" in kw:
            raise ValueError("Invalid parameter: response_format is not supported")
        if self.bad_first and len(self.calls) == 1:
            return NS(choices=[NS(message=NS(content='{"is_complaint": "maybe"}'))])
        body = respond(messages[0]["content"], messages[1]["content"])
        return NS(choices=[NS(message=NS(content="```json\n" + json.dumps(body) + "\n```"))])


class FakeEmbeddings:
    def create(self, model, input):
        vec = lambda t: [0.3, 1.0, 0.0] if t.startswith("Interests") else [1.0, 0.05, 0.0]
        return NS(data=[NS(embedding=vec(t)) for t in input])


def fake_client(**kw):
    return NS(chat=NS(completions=FakeChat(**kw)), embeddings=FakeEmbeddings())


def settings(db_path):
    return Settings(provider="gemini", api_key="test", embed_provider="gemini", db_path=db_path, workers=1,
                    min_authors=2, min_platforms=2)


class ProviderLayerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(str(Path(self.tmp.name) / "t.db"))
        self.s = settings(str(Path(self.tmp.name) / "t.db"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_extract_json(self):
        self.assertEqual(extract_json('Sure!\n```json\n{"a": 1}\n```'), '{"a": 1}')
        self.assertEqual(extract_json('blah {"a": {"b": 2}} end'), '{"a": {"b": 2}}')

    def test_json_mode_and_cache(self):
        c = fake_client()
        llm = LLM(self.s, self.db, client=c)
        self.assertTrue(llm.parse(PainScreen, "screen", "x").is_complaint)
        self.assertEqual(c.chat.completions.calls[0]["response_format"], {"type": "json_object"})
        llm.parse(PainScreen, "screen", "x")
        self.assertEqual(len(c.chat.completions.calls), 1)  # second call served from cache

    def test_repair_round_after_invalid_json(self):
        c = fake_client(bad_first=True)
        self.assertTrue(LLM(self.s, self.db, client=c).parse(PainScreen, "s", "y").is_complaint)
        self.assertEqual(len(c.chat.completions.calls), 2)

    def test_fallback_when_json_mode_rejected(self):
        c = fake_client(reject_json_mode=True)
        llm = LLM(self.s, self.db, client=c)
        self.assertTrue(llm.parse(PainScreen, "s", "z").is_complaint)
        self.assertNotIn("response_format", c.chat.completions.calls[-1])

    def test_provider_switch_from_env(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"SV_PROVIDER": "openai", "OPENAI_API_KEY": "k",
                                          "SV_MODEL_MAIN": ""}, clear=False):
            s = Settings.from_env()
        self.assertEqual((s.provider, s.structured, s.model_main, s.base_url),
                         ("openai", "parse", "gpt-4o", None))
        with mock.patch.dict(os.environ, {"SV_PROVIDER": "gemini", "GEMINI_API_KEY": "g",
                                          "SV_MODEL_MAIN": "", "SV_API_KEY": ""}, clear=False):
            s = Settings.from_env()
        self.assertEqual((s.api_key, s.structured, s.embed_model), ("g", "json", "gemini-embedding-001"))
        self.assertIn("generativelanguage", s.base_url)
        env = {k: "" for k in ("SV_PROVIDER", "SV_EMBED_PROVIDER", "SV_MODEL_MAIN", "SV_API_KEY",
                               "SV_EMBED_MODEL", "SV_BASE_URL")}
        env["DEEPSEEK_API_KEY"] = "d"
        with mock.patch.dict(os.environ, env, clear=False):
            s = Settings.from_env()            # default provider
        self.assertEqual((s.provider, s.api_key, s.model_main, s.embed_provider, s.embed_model),
                         ("deepseek", "d", "deepseek-chat", "local", "BAAI/bge-small-en-v1.5"))

    def test_local_embeddings_client(self):
        import numpy as np
        from unittest import mock
        from sv.llm import LocalEmbeddings
        fake = mock.MagicMock()
        fake.return_value.embed.side_effect = lambda xs: (np.ones(4) * len(x) for x in xs)
        with mock.patch.dict(sys.modules, {"fastembed": mock.MagicMock(TextEmbedding=fake)}):
            s = Settings(provider="deepseek", api_key="d", embed_provider="local", db_path=":memory:")
            llm = LLM(s, self.db, client=fake_client())
            m = llm.embed(["ab", "abc"])
        self.assertEqual(m.shape, (2, 4))
        self.assertIsInstance(llm.embed_client, LocalEmbeddings)


class ClaimTests(unittest.TestCase):
    L = {"M1": Fact("M1", "metric", "12 independent authors", "", 12),
         "C1": Fact("C1", "competitor", "X: Pricing: S$4.99 / month", "http://x"),
         "M5": Fact("M5", "metric", "top 5 in 80% of 1000 re-weightings", "", 80)}

    def test_numbers(self):
        self.assertEqual(numbers_in("S$4.99 and 1,200 users, 45%"), {"4.99", "1200", "45"})

    def test_supported_and_unsupported(self):
        self.assertEqual(check_claim("12 authors report it", ["M1"], self.L)["status"], "supported")
        self.assertEqual(check_claim("Priced at S$4.99", ["C1"], self.L)["status"], "supported")
        self.assertEqual(check_claim("80% robust", ["M5"], self.L)["status"], "supported")
        bad = check_claim("15 authors report it", ["M1"], self.L)
        self.assertEqual((bad["status"], bad["unsupported_numbers"]), ("unsupported_number", ["15"]))
        self.assertEqual(check_claim("Big demand", ["NOPE"], self.L)["status"], "no_fact")


class PipelineTests(unittest.TestCase):
    def test_end_to_end_with_fake_provider(self):
        from sv.m2_extract import run_clustering, run_extraction
        from sv.m3_score import run_annotation, run_scoring
        from sv.m4_fit import run_fit
        from sv import m9_landing, m10_pitch
        with tempfile.TemporaryDirectory() as tmp:
            dbp = str(Path(tmp) / "t.db")
            db, s = Database(dbp), settings(dbp)
            llm = LLM(s, db, client=fake_client())
            for pid, plat, author, text in POSTS:
                db.execute("INSERT INTO raw_posts(item_id,platform,source_url,text,post_date,author_id) "
                           "VALUES(?,?,?,?,?,?)", (pid, plat, f"https://example.com/{pid}", text,
                                                   "2026-10-01T00:00:00+00:00", author))
            db.put_json("profile", "id", 1, PROFILE)

            counts = run_extraction(llm, db, s, "shared bills")
            self.assertEqual(counts, {"accepted": 2, "quote_not_in_source": 1})  # fabricated quote dropped
            self.assertEqual(run_clustering(llm, db, s), 1)
            self.assertEqual(run_annotation(llm, db, s), 2)
            scored = run_scoring(db, s)
            self.assertEqual(scored[0]["n_authors"], 2)
            fit = run_fit(llm, db, s)[0]
            self.assertEqual(fit["dimensions"]["channel"]["score"], 0)      # uncited claim reset
            self.assertEqual(fit["dimensions"]["skills"]["score"], 2)
            cid = fit["cluster_id"]
            db.execute("INSERT INTO competitors(cluster_id, source_url, data) VALUES(?,?,?)",
                       (cid, "https://splitwise.example", json.dumps(
                           {"name": "Splitwise", "category": "direct", "one_liner": "Split bills",
                            "pricing_quote": "", "pricing_summary": "not published",
                            "source_url": "https://splitwise.example"})))

            out = Path(tmp) / "out"
            rec = m9_landing.generate(llm, db, s, cid, out_dir=out / "landing")
            page = (out / "landing" / cid / "system" / "index.html").read_text()
            self.assertIn("Stop chasing flatmates", page)
            self.assertNotIn("5000", page)
            self.assertNotIn("Saves 4 hours", page)
            self.assertNotIn("who paid", page)              # fake fact id dropped
            self.assertNotIn("<script>alert", page)          # escaped
            self.assertIn("https://example.com/p1", page)    # evidence quote linked
            self.assertIn('data-netlify="true"', page)
            self.assertGreaterEqual(rec["audit"]["dropped"], 3)
            base = m9_landing.generate(llm, db, s, cid, baseline=True, out_dir=out / "landing")
            self.assertEqual(base["variant"], "baseline")

            summ = m9_landing.log_metrics(db, cid, visits=10, signups=4, tiers={"Plus": 3})
            self.assertAlmostEqual(summ["conversion"], 0.4)
            with self.assertRaises(SystemExit):
                m9_landing.log_metrics(db, cid, visits=1, signups=2)

            p = m10_pitch.generate(llm, db, s, cid, out_dir=out / "pitch")
            deck = (out / "pitch" / cid / "deck.html").read_text()
            md = (out / "pitch" / cid / "onepager.md").read_text()
            self.assertIn("Flatmates find bill splitting tedious", deck)
            self.assertNotIn("40% of students", deck)
            self.assertNotIn("Huge market demand", deck)
            self.assertIn("We will build a shared-bills app", deck)   # kept as hypothesis
            self.assertNotIn("Strong early traction", deck)            # no T* fact cited
            self.assertIn("10 visits, 4 sign-ups", deck)               # written from logged data
            self.assertIn("conversion 40%", deck)
            self.assertIn("Market size not estimated", deck)
            self.assertIn("https://example.com/p1", md)
            self.assertEqual(deck.count('class="slide"'), 10)
            a = p["audit"]
            self.assertEqual(a["claims"], a["supported"] + a["no_fact"] + a["unsupported_number"])


if __name__ == "__main__":
    unittest.main()
