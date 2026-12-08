"""Development-set runner (offline, fake model): cases load, every prompt runs, scores add up."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from sv11 import prompts, rules
from sv11.config import Settings
from sv11.db import Database
from sv11.llm import LLM
from tests.fakes import FakeOpenAI
from tools import dev_eval

CASES = Path(__file__).resolve().parent.parent / "eval_dev" / "cases.json"


class DevEvalTest(unittest.TestCase):
    def test_cases_are_english_and_renderable(self):
        cases = json.loads(CASES.read_text("utf-8"))
        self.assertEqual(len(cases), 39)
        for c in cases:
            self.assertTrue(c["evidence"], c["case_id"])
            self.assertEqual(set(c["labels"]) >= {"A", "B", "C", "D", "E"}, True)
            text = prompts.render_case(c)
            self.assertNotRegex(text, r"[㐀-鿿]")
            rules.features(c)

    def test_majority_and_scores(self):
        cases = [{"case_id": "x", "labels": {"A": "drop", "B": "drop", "C": "drop", "D": "pivot", "E": "proceed"}},
                 {"case_id": "y", "labels": {"A": "proceed", "B": "proceed", "C": "drop", "D": "drop", "E": "pivot"}}]
        self.assertEqual(dev_eval.majority(cases[1]["labels"]), {"proceed", "drop"})
        sc = dev_eval.score(cases, {"x": "proceed", "y": "drop"})
        self.assertEqual((sc["match"], sc["drop_recall"], sc["false_proceed"], sc["false_drop"]),
                         (1, (0, 1), (1, 1), (0, 0)))

    def test_runs_every_prompt_on_every_case(self):
        fake = FakeOpenAI(verdicts=("drop",))
        llm = LLM(Settings(db_path=":memory:"), Database(":memory:"), fake)
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            md = dev_eval.main(["--prompts", "m11_v3", "m11_v5", "--runs", "1"], llm=llm, out=d)
            rows = (Path(d) / "runs.jsonl").read_text("utf-8").splitlines()
        self.assertEqual(len(rows), 78)
        self.assertIn("| always drop |", md)
        self.assertIn("| B13 | free Splitwise alternative |", md)


if __name__ == "__main__":
    unittest.main()
