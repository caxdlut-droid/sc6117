"""M1 file input: a business plan (PDF, Word, text, Markdown) instead of, or before, the
conversation.

Text is read in code; the LLM fills the profile and idea fields and must quote the
document for each one. A field whose quote is not found in the document is dropped
(it stays unknown) and reported, so a document can never add facts the founder did not
write. Missing fields are then asked in the conversation as usual."""
from __future__ import annotations

import io
import re

from .llm import LLM
from .prompts import M1_DOCUMENT_SYSTEM
from .schemas import DocumentExtraction
from .textutil import quote_ok

SUPPORTED = {".pdf": "PDF", ".docx": "Word", ".txt": "text", ".md": "Markdown"}
MAX_BYTES = 5 * 1024 * 1024
MAX_CHARS = 40_000            # text sent to the model; longer documents are cut (reported)
PROFILE_FIELDS = ("interests", "skills", "budget_sgd", "hours_per_week", "network", "location")
IDEA_FIELDS = ("target_customer", "problem", "solution")


class DocumentError(ValueError):
    """The file cannot be used; the message says why and what to do instead."""


def _ext(name: str) -> str:
    m = re.search(r"\.[A-Za-z0-9]+$", name or "")
    return m.group(0).lower() if m else ""


def read_document(filename: str, data: bytes) -> str:
    ext = _ext(filename)
    if ext not in SUPPORTED:
        raise DocumentError(f"unsupported file type {ext or '(none)'}; use {', '.join(SUPPORTED)}")
    if len(data) > MAX_BYTES:
        raise DocumentError(f"file larger than {MAX_BYTES // (1024 * 1024)} MB")
    if ext in (".txt", ".md"):
        for enc in ("utf-8-sig", "utf-16", "gb18030", "latin-1"):
            try:
                text = data.decode(enc)
                break
            except UnicodeDecodeError:
                continue
    elif ext == ".pdf":
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise DocumentError("the PDF is password-protected; export an unprotected copy")
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except PdfReadError as e:
            raise DocumentError(f"could not read the PDF: {e}") from e
    else:  # .docx
        from docx import Document
        try:
            doc = Document(io.BytesIO(data))
        except Exception as e:  # noqa: BLE001  (zip / xml errors)
            raise DocumentError(f"could not read the Word file: {e}") from e
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        text = "\n".join(parts)
    text = re.sub(r"[ \t]+", " ", text).strip()
    if len(re.sub(r"\s", "", text)) < 50:
        raise DocumentError("no readable text found (a scanned PDF has none); "
                            "upload a text-based PDF, a Word file, or paste the text in the conversation")
    return text


def extract_from_document(llm: LLM, filename: str, text: str) -> dict:
    """Returns {"profile": {...}, "idea": {...}, "found": [...], "dropped": [...], ...}.
    found = fields with a verified quote; dropped = fields whose quote is not in the text."""
    truncated = len(text) > MAX_CHARS
    body = text[:MAX_CHARS]
    out = llm.json(DocumentExtraction, M1_DOCUMENT_SYSTEM, f"DOCUMENT ({filename}):\n{body}",
                   purpose="m1_document")
    profile, idea, found, dropped = {}, {}, [], []
    for f in PROFILE_FIELDS + IDEA_FIELDS:
        part = getattr(out, f)
        value = part.values if hasattr(part, "values") else part.value
        value = [v.strip() for v in value if v and v.strip()] if isinstance(value, list) else value
        if isinstance(value, str):
            value = value.strip() or None
        if value in (None, []):
            continue
        if not part.quote or not quote_ok(body, part.quote):
            dropped.append({"field": f, "value": value, "quote": part.quote,
                            "why": "quote not found in the document"})
            continue
        if f in ("budget_sgd", "hours_per_week"):
            value = float(value)
            if f == "budget_sgd":
                value = int(value) if value == int(value) else value
        (profile if f in PROFILE_FIELDS else idea)[f] = value
        found.append({"field": f, "value": value, "quote": part.quote})
    return {"filename": filename, "chars": len(text), "truncated": truncated,
            "profile": profile, "idea": idea, "found": found, "dropped": dropped}
