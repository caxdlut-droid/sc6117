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

    def test_competitors_deduplicated_and_every_caveat_kept(self):
        for p in REPORTS:
            report = load(p)
            case = convert.report_to_case(report, p.stem)
            comps = [e for e in case["evidence"] if e["id"].startswith("M5-")]
            keys = [convert._competitor_key(e["text"].split(" is a")[0]) for e in comps]
            self.assertEqual(len(keys), len(set(keys)), keys)
            shown = {q["fit"]["cluster_id"] for q in report["pains"]} & {e["id"] for e in case["evidence"]}
            want = sum(len(q["counter_evidence"]) for q in report["pains"] if q["fit"]["cluster_id"] in shown)
            self.assertEqual(sum(e["type"] == "Report caveat" for e in case["evidence"]), want)
            self.assertTrue(any("already serve this pain" in e["text"] for e in case["evidence"]))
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

    def test_ablation_settings_reproduce_earlier_inputs(self):
        # converter 1.0 (first trial) and 1.1 (first real_check) produced 46/42 and 40/37 items
        want = {"ntu_shared_bills_2026-12-01": (46, 45, 41, 40), "web_demo_2026-12-01": (42, 41, 38, 37)}
        flags = [(False, False), (True, False), (False, True), (True, True)]
        for p in REPORTS:
            got = tuple(len(convert.report_to_case(load(p), p.stem, dedupe_competitors=d, skip_repeated_caveats=k)["evidence"])
                        for d, k in flags)
            self.assertEqual(got, want[p.stem])
        self.assertEqual(convert.report_to_case(load(REPORTS[0]), "x"),
                         convert.report_to_case(load(REPORTS[0]), "x", dedupe_competitors=True, skip_repeated_caveats=False))

    def test_empty_report_gives_no_evidence(self):
        self.assertEqual(convert.report_to_case({}, "x")["evidence"], [])


if __name__ == "__main__":
    unittest.main()
