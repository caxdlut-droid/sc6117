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

    def test_competitors_deduplicated_and_every_caveat_kept_in_1_2(self):
        for p in REPORTS:
            report = load(p)
            case = convert.report_to_case(report, p.stem, **convert.LEGACY_1_2)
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
            got = tuple(len(convert.report_to_case(load(p), p.stem, dedupe_competitors=d, skip_repeated_caveats=k,
                                                   **convert.LEGACY_1_2)["evidence"])
                        for d, k in flags)
            self.assertEqual(got, want[p.stem])

    def test_1_3_competitors_from_the_idea_pain_and_caveats_once(self):
        for p in REPORTS:
            report = load(p)
            new = convert.report_to_case(report, p.stem, **convert.LEGACY_1_3)
            old = convert.report_to_case(report, p.stem, **convert.LEGACY_1_2)
            comps = [e for e in new["evidence"] if e["id"].startswith("M5-")]
            self.assertTrue(0 < len(comps) <= 5)
            self.assertLessEqual(len(comps), sum(e["id"].startswith("M5-") for e in old["evidence"]))
            matched = set(report["idea_check"]["matched_cluster_ids"])
            for e in comps:                                   # every competitor belongs to the idea's pain
                pains = e["text"].split(" competitor for ")[1].split(".")[0].split(", ")
                self.assertTrue(set(pains) & matched, e["text"])
            for kind in convert.REPEATED_CAVEATS:            # repeated caveats: once, not dropped
                n_old = sum(kind in e["text"] for e in old["evidence"])
                n_new = sum(kind in e["text"] for e in new["evidence"])
                self.assertEqual(n_new, min(n_old, 1), kind)
            direct = [e for e in comps if " is a direct " in e["text"]]
            self.assertEqual(comps[:len(direct)], direct)     # direct competitors first
            # pains, quotes and gaps are the same as in 1.2
            core = lambda c: [e for e in c["evidence"] if e["type"] not in ("Alternative", "Report caveat")]  # noqa: E731
            self.assertEqual(core(new), core(old))

    def test_1_4_adds_product_complaints_as_competitor_gaps(self):
        report = load(REPORTS[0])
        shown = report["pains"][0]["fit"]["cluster_id"]
        pcs = [{"cluster_id": f"C9{i}", "canonical_pain": f"App {i} keeps crashing", "n_authors": 6 + i,
                "n_platforms": 2, "evidence": [{"quote": f"The app crashed again {i}", "source_url": f"https://x/{i}",
                                                 "post_date": "2026-01-01"}]} for i in range(4)]
        report = {**report, "product_complaints": [{"cluster_id": shown, "canonical_pain": "dup"}] + pcs}
        case = convert.report_to_case(report, "x")
        gaps = [e for e in case["evidence"] if e["id"].startswith("C9")]
        self.assertEqual([e["id"] for e in gaps], ["C90", "C91"])       # 3 at most, the shown pain skipped
        self.assertEqual(gaps[0]["type"], "Competitor gap")
        self.assertIn("6 authors complain about an existing product", gaps[0]["text"])
        self.assertEqual(gaps[0]["original"], "The app crashed again 0")
        ids = [e["id"] for e in case["evidence"]]
        self.assertEqual(len(ids), len(set(ids)))
        before = convert.report_to_case(report, "x", **convert.LEGACY_1_3)
        self.assertEqual(len(case["evidence"]) - len(before["evidence"]), 2)
        self.assertNotIn("https://", prompts.render_case(case))

    def test_without_an_idea_match_the_top_pain_gives_the_competitors(self):
        report = load(REPORTS[0])
        report = {**report, "idea_check": {**report["idea_check"], "matched_cluster_ids": []}}
        case = convert.report_to_case(report, "x")
        top = sorted(report["pains"], key=lambda q: q["fit"].get("evidence_rank") or 10**6)[0]["fit"]["cluster_id"]
        comps = [e for e in case["evidence"] if e["id"].startswith("M5-")]
        self.assertTrue(comps)
        self.assertTrue(all(f"competitor for {top}" in e["text"] for e in comps))

    def test_empty_report_gives_no_evidence(self):
        self.assertEqual(convert.report_to_case({}, "x")["evidence"], [])


if __name__ == "__main__":
    unittest.main()
