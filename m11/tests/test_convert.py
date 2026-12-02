"""M1-M5 report -> M11 case (no key, no network)."""
import json
import unittest
from pathlib import Path

from sv11 import convert, md_report, prompts, rules

EX = Path(__file__).resolve().parent.parent / "examples" / "reports"
REPORTS = sorted(EX.glob("*.json"))


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


class ConvertTest(unittest.TestCase):
    def test_examples_match_their_markdown_source(self):
        self.assertGreaterEqual(len(REPORTS), 2)
        for p in REPORTS:
            self.assertEqual(load(p), md_report.load(EX / "source_md" / f"{p.stem}.md"), p.name)

    def test_ids_come_from_the_report_and_are_unique(self):
        for p in REPORTS:
            report = load(p)
            case = convert.report_to_case(report, p.stem)
            ids = [e["id"] for e in case["evidence"]]
            self.assertEqual(len(ids), len(set(ids)), p.name)
            quotes = {e["item_id"]: e for q in report["pains"] for e in q["score"]["evidence"]}
            for e in case["evidence"]:
                if e["id"] in quotes:
                    self.assertEqual(e["original"], convert._cut(quotes[e["id"]]["quote"]))
                    self.assertEqual(e["url"], quotes[e["id"]]["source_url"])
            self.assertIn(case["evidence"][0]["id"], report["idea_check"]["matched_cluster_ids"])

    def test_competitors_deduplicated_and_caveats_not_repeated(self):
        for p in REPORTS:
            case = convert.report_to_case(load(p), p.stem)
            comps = [e for e in case["evidence"] if e["id"].startswith("M5-")]
            keys = [convert._competitor_key(e["text"].split(" is a")[0]) for e in comps]
            self.assertEqual(len(keys), len(set(keys)), keys)
            self.assertFalse(any("already serve this pain" in e["text"] for e in case["evidence"]))
        self.assertEqual(convert._competitor_key("tricount: Split & Settle Bills"), "tricount")
        self.assertEqual(convert._competitor_key("Splid – Split group bills"), "splid")

    def test_types_feed_the_gates_and_urls_stay_out_of_the_prompt(self):
        case = convert.report_to_case(load(REPORTS[0]), "x")
        f = rules.features(case)
        self.assertGreater(f.pain, 0)
        self.assertGreater(f.alternatives, 0)
        self.assertFalse(f.self_report_only)
        text = prompts.render_case(case)
        self.assertNotIn("https://", text)

    def test_empty_report_gives_no_evidence(self):
        self.assertEqual(convert.report_to_case({}, "x")["evidence"], [])


if __name__ == "__main__":
    unittest.main()
