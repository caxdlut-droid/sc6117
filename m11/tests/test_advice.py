"""Advice pipeline with a fake OpenAI client: runs, retry, gates, majority vote, cache."""
import json
import unittest
from pathlib import Path

from sv11 import advice as adv
from sv11 import prompts
from sv11.config import Settings
from sv11.db import Database
from sv11.llm import LLM
from tests.fakes import FakeOpenAI

REPORT = json.loads((Path(__file__).resolve().parent.parent / "examples" / "reports"
                     / "ntu_shared_bills_2026-12-01.json").read_text(encoding="utf-8"))


def make(fake, **kw):
    s = Settings(db_path=":memory:", **kw)
    return LLM(s, Database(":memory:"), fake), s


class AdviceTest(unittest.TestCase):
    def test_call_is_the_evaluated_one(self):
        fake = FakeOpenAI()
        llm, s = make(fake)
        adv.advise(llm, s, REPORT)
        self.assertEqual(len(fake.calls), 3)
        c = fake.calls[0]
        self.assertEqual((c["model"], c["temperature"]), ("gpt-4.1-mini", 0.2))
        self.assertEqual(c["messages"][0]["content"], prompts.M11_V3_SYSTEM)
        self.assertEqual(c["response_format"], {"type": "json_schema", "json_schema": prompts.M11_SCHEMA})

    def test_prompt_v4_is_selectable(self):
        from sv11 import prompts_v4
        fake = FakeOpenAI()
        llm, s = make(fake, prompt_version="m11_v4")
        a = adv.advise(llm, s, REPORT)
        self.assertEqual(fake.calls[0]["messages"][0]["content"], prompts_v4.M11_V4_SYSTEM)
        self.assertEqual(fake.calls[0]["response_format"], {"type": "json_schema", "json_schema": prompts.M11_SCHEMA})
        self.assertEqual(a["meta"]["prompt_version"], "m11_v4")
        self.assertNotEqual(a["advice_id"], adv.advice_id(REPORT, Settings(db_path=":memory:")))
        from sv11 import prompts_v5
        fake5 = FakeOpenAI()
        llm5, s5 = make(fake5, prompt_version="m11_v5")
        self.assertEqual(adv.advise(llm5, s5, REPORT)["meta"]["prompt_version"], "m11_v5")
        self.assertEqual(fake5.calls[0]["messages"][0]["content"], prompts_v5.M11_V5_SYSTEM)
        with self.assertRaises(ValueError):
            adv.advise(*make(FakeOpenAI(), prompt_version="m11_v9"), REPORT)

    def test_unanimous(self):
        llm, s = make(FakeOpenAI(verdicts=("drop",), confidence="high"))
        a = adv.advise(llm, s, REPORT, "rep_1")
        self.assertEqual((a["verdict"], a["confidence"]), ("drop", "high"))
        self.assertEqual(a["agreement"], {"runs": 3, "majority": 3, "votes": {"drop": 3}, "has_majority": True})
        self.assertEqual(a["service_notes"], [])
        ids = {e["id"] for e in a["evidence"]}
        self.assertTrue(all(i in ids for p in a["reasons"] for i in p["evidence_ids"]))

    def test_two_of_three_caps_confidence(self):
        llm, s = make(FakeOpenAI(verdicts=("pivot", "drop", "pivot"), confidence="high"))
        a = adv.advise(llm, s, REPORT)
        self.assertEqual((a["verdict"], a["confidence"]), ("pivot", "medium"))
        self.assertEqual(a["agreement"]["majority"], 2)
        self.assertTrue(a["pivot_target"] and a["pivot_evidence_ids"])
        self.assertIn("capped at medium", a["service_notes"][0])

    def test_no_majority_is_low(self):
        llm, s = make(FakeOpenAI(verdicts=("proceed", "pivot", "drop")))
        a = adv.advise(llm, s, REPORT)
        self.assertEqual((a["verdict"], a["confidence"]), ("proceed", "low"))
        self.assertFalse(a["agreement"]["has_majority"])

    def test_unknown_id_is_retried_once(self):
        fake = FakeOpenAI(bad_first=True)
        llm, s = make(fake)
        a = adv.advise(llm, s, REPORT)
        self.assertEqual(len(fake.calls), 4)
        self.assertTrue(a["runs"][0]["retried"])
        self.assertTrue(all(r["valid"] for r in a["runs"]))
        self.assertIn("Correct the following issues", fake.calls[1]["messages"][1]["content"])

    def test_cache_makes_repeat_free(self):
        fake = FakeOpenAI()
        llm, s = make(fake)
        adv.advise(llm, s, REPORT)
        a = adv.advise(llm, s, REPORT)
        self.assertEqual(len(fake.calls), 3)
        self.assertTrue(all(r["cache_hit"] for r in a["runs"]))

    def test_advice_id_depends_on_report_and_config(self):
        _, s = make(FakeOpenAI())
        self.assertEqual(adv.advice_id(REPORT, s), adv.advice_id(json.loads(json.dumps(REPORT)), s))
        self.assertNotEqual(adv.advice_id(REPORT, s), adv.advice_id({**REPORT, "idea": {}}, s))
        self.assertNotEqual(adv.advice_id(REPORT, s), adv.advice_id(REPORT, Settings(db_path=":memory:", runs=5)))

    def test_api_failure_and_empty_report(self):
        llm, s = make(FakeOpenAI(fail=True))
        with self.assertRaises(RuntimeError):
            adv.advise(llm, s, REPORT)
        with self.assertRaises(adv.AdviceError):
            adv.advise(llm, s, {"idea": {"solution": "x"}, "pains": []})


if __name__ == "__main__":
    unittest.main()
