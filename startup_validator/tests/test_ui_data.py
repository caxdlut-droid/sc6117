"""Seeds a temp database with hand-made rows and checks the UI data layer. No network."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sv.db import Database  # noqa: E402
from sv.ui_data import eval_metrics, funnel, idea_cards, pain_rows, score_rows  # noqa: E402


def seed(db: Database):
    posts = [("p1", "reddit", "I hate tracking expenses in Excel", 1), ("p2", "hackernews", "wish there was an app", 1),
             ("p3", "reddit", "lol so bad (joke)", 1), ("p4", "playstore", "nice app", 5)]
    for pid, plat, text, _ in posts:
        db.execute("INSERT INTO raw_posts(item_id,platform,source_url,text,post_date,author_id) VALUES(?,?,?,?,?,?)",
                   (pid, plat, f"http://x/{pid}", text, "2026-10-01T00:00:00+00:00", pid))
    ext = lambda q: json.dumps({"pain_summary": "tracking is tedious", "quote": q, "pain_type": "time",
                                "willingness_to_pay_signal": "implicit"})
    db.execute("INSERT INTO pain_items VALUES('p1','extract',1,1,'exact','',?)", (ext("hate tracking"),))
    db.execute("INSERT INTO pain_items VALUES('p2','extract',1,1,'fuzzy','',?)", (ext("wish there was"),))
    db.execute("INSERT INTO pain_items VALUES('p3','extract',0,0,'failed','quote_not_in_source',?)", (ext("made up"),))
    db.execute("INSERT INTO pain_items VALUES('p4','prefilter',0,0,'','',NULL)")
    db.execute("INSERT INTO clusters VALUES('C000','T00','Expense tracking is tedious',?,?,'ok')",
               (json.dumps(["p1", "p2"]), json.dumps([])))
    db.put_json("annotations", "item_id", "p1", {"item_id": "p1", "downgraded": True})
    db.put_json("annotations", "item_id", "p2", {"item_id": "p2", "downgraded": False})
    db.put_json("scores", "cluster_id", "C000", {"cluster_id": "C000", "rank": 1, "evidence_score": 55.0,
                                                 "evidence": [], "flags": ["low_evidence"]})
    db.put_json("fit_results", "cluster_id", "C000", {
        "cluster_id": "C000", "rank": 1, "combined": 30.0, "fit_score": 0.6, "evidence_score": 55.0,
        "citation_downgrades": ["skills: score 2 -> 0 (citation not found in profile)"]})
    comp = {"name": "X", "category": "direct", "pricing_summary": "unverified (quote not in page)",
            "source_url": "http://c"}
    db.execute("INSERT INTO competitors(cluster_id, source_url, data) VALUES('C000','http://c',?)", (json.dumps(comp),))
    db.put_json("gaps", "cluster_id", "C000", {"cluster_id": "C000", "coverage": "competitors_found",
                                              "gaps": [{"gap": "g", "quote": "q"}]})


class UiDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(str(Path(self.tmp.name) / "t.db"))
        seed(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def test_funnel(self):
        f = funnel(self.db)
        self.assertEqual((f["raw_posts"], f["passed_prefilter"], f["accepted"], f["quote_verified"]), (4, 3, 2, 2))
        self.assertEqual(f["extracted_pain"], 3)

    def test_pain_rows_hide_rejected_by_default(self):
        self.assertEqual({r["item_id"] for r in pain_rows(self.db)}, {"p1", "p2"})
        rows = pain_rows(self.db, include_rejected=True)
        self.assertEqual(len(rows), 3)
        self.assertEqual({r["item_id"]: r["status"] for r in rows}["p3"], "quote_not_in_source")
        self.assertEqual({r["item_id"]: r["cluster_id"] for r in rows}["p1"], "C000")

    def test_idea_cards_join(self):
        c = idea_cards(self.db)[0]
        self.assertEqual(len(c["competitors"]), 1)
        self.assertEqual(c["scan"]["coverage"], "competitors_found")
        self.assertEqual(c["score_detail"]["evidence_score"], 55.0)

    def test_eval_metrics(self):
        m = eval_metrics(self.db)
        self.assertAlmostEqual(m["quote_verified_rate"], 2 / 3)
        self.assertEqual(m["annotations_downgraded"], 1)
        self.assertEqual(m["fit_citation_downgrades"], 1)
        self.assertEqual(m["prices_unverified"], 1)
        self.assertEqual(m["verified_gaps"], 1)
        self.assertEqual(m["verify_methods"], {"exact": 1, "fuzzy": 1, "failed": 1})

    def test_empty_db_does_not_crash(self):
        empty = Database(str(Path(self.tmp.name) / "e.db"))
        self.assertEqual(funnel(empty)["raw_posts"], 0)
        self.assertIsNone(eval_metrics(empty)["quote_verified_rate"])
        self.assertEqual(idea_cards(empty), [])
        self.assertEqual(score_rows(empty), [])


if __name__ == "__main__":
    unittest.main()
