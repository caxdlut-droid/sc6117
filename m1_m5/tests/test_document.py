"""Business plan as input: reading PDF / DOCX / TXT / MD, quote-checked extraction, the
upload endpoint, and continuing the conversation and validation after an upload."""
import io
import os
import re
import tempfile
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app import create_app
from sv import m5_competitors as m5
from sv.config import Settings
from sv.db import Database
from sv.m1_document import DocumentError, extract_from_document, read_document
from sv.m2_collect import save_posts
from tests.test_api import FakeDeepSeekApi
from tests.test_pipeline import fake_web, posts

PLAN = """HallSplit - business plan (draft)
Founder: I am an NTU student interested in personal finance and shared living costs.
I have built Flask web apps in Python for 2 years and know basic React.
We have a budget of S$800 for the first three months.
Our first users are flatmates sharing a flat in NTU halls, who track shared bills by hand.
"""


def make_pdf(text: str) -> bytes:
    """A minimal one-page PDF with a text layer (no extra dependencies)."""
    lines = text.strip().splitlines()
    stream = "BT /F1 10 Tf 40 800 Td 14 TL " + " ".join(
        "(" + ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") '" for ln in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def make_docx(text: str) -> bytes:
    from docx import Document
    d = Document()
    for ln in text.strip().splitlines():
        d.add_paragraph(ln)
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Hours per week", "10 hours per week"
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


class ReadDocumentTests(unittest.TestCase):
    def test_all_supported_formats_give_text(self):
        for name, data in [("plan.txt", PLAN.encode()), ("plan.md", ("# Plan\n" + PLAN).encode("utf-8-sig")),
                           ("plan.pdf", make_pdf(PLAN)), ("plan.docx", make_docx(PLAN))]:
            text = read_document(name, data)
            self.assertIn("budget of S$800", text, name)
        self.assertIn("10 hours per week", read_document("plan.docx", make_docx(PLAN)))   # tables too

    def test_unusable_files_are_refused_with_a_reason(self):
        with self.assertRaisesRegex(DocumentError, "unsupported"):
            read_document("plan.pptx", b"x")
        with self.assertRaisesRegex(DocumentError, "larger"):
            read_document("plan.txt", b"a" * (5 * 1024 * 1024 + 1))
        with self.assertRaisesRegex(DocumentError, "no readable text"):
            read_document("scan.pdf", make_pdf("x"))                  # e.g. a scanned page
        with self.assertRaisesRegex(DocumentError, "could not read"):
            read_document("plan.docx", b"not a zip")
        from pypdf import PdfReader, PdfWriter
        w = PdfWriter()
        w.append(PdfReader(io.BytesIO(make_pdf(PLAN))))
        w.encrypt("secret")
        buf = io.BytesIO()
        w.write(buf)
        with self.assertRaisesRegex(DocumentError, "password"):
            read_document("locked.pdf", buf.getvalue())


class FakeDocLLM:
    def __init__(self, answer):
        self.answer = answer

    def json(self, schema, system, user, **kw):
        return schema.model_validate(self.answer)


def doc_answer(**over):
    empty = {"value": None, "quote": ""}
    base = {"interests": {"values": ["personal finance"], "quote": "interested in personal finance"},
            "skills": {"values": ["Python, 2 years, Flask web apps"],
                       "quote": "I have built Flask web apps in Python for 2 years"},
            "budget_sgd": {"value": 800, "quote": "We have a budget of S$800"},
            "hours_per_week": dict(empty), "network": {"values": [], "quote": ""}, "location": dict(empty),
            "target_customer": {"value": "flatmates in NTU halls", "quote": "flatmates sharing a flat in NTU halls"},
            "problem": {"value": "tracking shared bills by hand", "quote": "track shared bills by hand"},
            "solution": dict(empty)}
    base.update(over)
    return base


class ExtractTests(unittest.TestCase):
    def test_fields_need_a_quote_found_in_the_document(self):
        ans = doc_answer(location={"value": "Singapore", "quote": "We are based in Singapore"},   # not in PLAN
                         solution={"value": "an app", "quote": ""})                              # no quote
        res = extract_from_document(FakeDocLLM(ans), "plan.txt", PLAN)
        self.assertEqual(res["profile"], {"interests": ["personal finance"],
                                          "skills": ["Python, 2 years, Flask web apps"], "budget_sgd": 800})
        self.assertEqual(res["idea"], {"target_customer": "flatmates in NTU halls",
                                       "problem": "tracking shared bills by hand"})
        self.assertEqual(sorted(d["field"] for d in res["dropped"]), ["location", "solution"])
        self.assertFalse(res["truncated"])


class FakeDeepSeekDoc(FakeDeepSeekApi):
    def route(self, system, user):
        if system.startswith("You read a founder's business plan"):
            return doc_answer()
        if system.startswith("You build a founder profile") and "from document" in user:
            full = "12 hours" in user
            return {"interests": ["personal finance"], "skills": ["Python, 2 years, Flask web apps"],
                    # a stricter re-extraction misses a document fact (budget):
                    "budget_sgd": None, "hours_per_week": 12 if full else None,
                    "network": ["NTU hall residents"] if full else [], "location": "Singapore" if full else None,
                    "vague_fields": [], "follow_up_questions": []}
        if system.startswith("You record a founder's startup idea") and "from document" in user:
            done = "web app" in user
            return {"target_customer": "flatmates in NTU halls",
                    "problem": "Tracking and splitting shared household expenses among flatmates is tedious",
                    "solution": "a web app that splits shared bills" if done else None, "follow_up_questions": []}
        return super().route(system, user)


class UploadApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.s = Settings(db_path=str(Path(self.tmp.name) / "sv.db"), embed_backend="tfidf", workers=2,
                          cluster_method="agglomerative", agglo_distance=0.6, max_web_pages=2)
        self._orig = {k: getattr(m5, k) for k in ("web_search", "fetch_page", "store_search", "store_low_reviews")}
        patch = {}
        fake_web(patch)
        for k, v in patch.items():
            setattr(m5, k, v)
        self.c = TestClient(create_app(self.s, FakeDeepSeekDoc()))
        save_posts(Database(self.s.db_path), posts())
        self.sid = self.c.post("/api/sessions").json()["session_id"]

    def tearDown(self):
        for k, v in self._orig.items():
            setattr(m5, k, v)
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def upload(self, name, data, status=200):
        r = self.c.post(f"/api/sessions/{self.sid}/documents", files={"file": (name, data)})
        self.assertEqual(r.status_code, status, r.text)
        return r.json()

    def test_upload_then_chat_then_validate(self):
        out = self.upload("plan.pdf", make_pdf(PLAN))
        self.assertEqual({f["field"] for f in out["found"]},
                         {"interests", "skills", "budget_sgd", "target_customer", "problem"})
        self.assertEqual(out["profile"]["budget_sgd"], 800)
        self.assertEqual(out["profile_missing"], ["hours_per_week", "network", "location"])
        self.assertEqual((out["stage"], len(out["questions"])), ("profile", 3))
        self.assertEqual((out["idea"]["version"], out["idea"]["missing"]), (1, ["solution"]))
        ses = self.c.get(f"/api/sessions/{self.sid}").json()
        self.assertEqual(ses["documents"][0]["filename"], "plan.pdf")
        self.assertTrue(any("from document plan.pdf" in x for x in ses["transcript"]))

        # the chat fills the gaps and keeps what came from the document
        r = self.c.post(f"/api/sessions/{self.sid}/messages",
                        json={"text": "12 hours a week; I reach NTU hall residents; based in Singapore."}).json()
        self.assertEqual(r["stage"], "idea")
        self.assertEqual((r["profile"]["budget_sgd"], r["missing"]), (800, []))   # document fact kept
        r = self.c.post(f"/api/sessions/{self.sid}/messages",
                        json={"text": "I would build a web app that splits shared bills."}).json()
        self.assertEqual((r["stage"], r["idea"]["missing"], r["idea"]["target_customer"]),
                         ("ready", [], "flatmates in NTU halls"))

        # validation works from a document-started session
        v = self.c.post(f"/api/sessions/{self.sid}/validate", json={"domain": "shared living"}).json()
        for _ in range(600):
            task = self.c.get(f"/api/tasks/{v['task']['id']}").json()
            if task["status"] in ("done", "failed"):
                break
            time.sleep(0.05)
        self.assertEqual(task["status"], "done", task)
        rep = self.c.get(f"/api/reports/{task['report_id']}").json()
        self.assertEqual(rep["report"]["profile"]["budget_sgd"], 800)

    def test_bad_files_get_clear_errors(self):
        self.assertIn("unsupported", self.upload("plan.pptx", b"x", 415)["detail"])
        self.assertIn("larger", self.upload("plan.txt", b"a" * (5 * 1024 * 1024 + 1), 413)["detail"])
        self.assertIn("no readable text", self.upload("scan.pdf", make_pdf("x"), 422)["detail"])
        self.assertEqual(self.c.post("/api/sessions/nope/documents",
                                     files={"file": ("p.txt", PLAN.encode())}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
