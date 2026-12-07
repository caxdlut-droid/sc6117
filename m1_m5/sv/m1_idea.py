"""M1 (idea part): the founder's own idea, versioned.

The plan's first layer asks the user for a profile AND an idea (target customer,
problem, solution). Every change creates a new IdeaVersion; earlier versions are kept,
so a report always says which idea version it checked. Fields the user did not give
stay null ("unknown"), never filled in by the model.

idea_check() finds the M3 clusters that state the idea's problem, so the report can say
whether the collected evidence supports THIS idea, only weakly supports it, or does not
cover it at all. Candidates = clusters most similar to the problem (embeddings) plus the
strongest clusters by evidence; an LLM judges each candidate as same_problem / related /
unrelated (invented ids are ignored); code decides the verdict from the flags."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .config import Settings
from .db import Database
from .embed import Embedder, cosine_sim
from .llm import LLM
from .llm import StructureError
from .prompts import M1_IDEA_MATCH_SYSTEM, M1_IDEA_SYSTEM, M1_PIVOT_SYSTEM, M1_TRANSLATE_SYSTEM
from .schemas import IdeaExtraction, IdeaMatch, IdeaPivot, Translation

IDEA_FIELDS = ("target_customer", "problem", "solution")


def extract_idea(llm: LLM, text: str, lang: str = "en") -> dict:
    from .i18n import LLM_NOTE
    out = llm.json(IdeaExtraction, M1_IDEA_SYSTEM, "Founder wrote:\n" + text + LLM_NOTE.get(lang, ""),
                   purpose="m1_idea")
    return out.model_dump()


def latest_idea(db: Database) -> dict | None:
    rows = db.query("SELECT data FROM ideas ORDER BY version DESC LIMIT 1")
    return json.loads(rows[0]["data"]) if rows else None


def list_ideas(db: Database) -> list[dict]:
    return [json.loads(r["data"]) for r in db.query("SELECT data FROM ideas ORDER BY version")]


def save_idea(db: Database, changes: dict, note: str = "") -> dict:
    """New version = previous version + the given non-empty changes. Returns the new version."""
    prev = latest_idea(db) or {f: None for f in IDEA_FIELDS}
    data = {f: prev.get(f) for f in IDEA_FIELDS}
    for f in IDEA_FIELDS:
        v = changes.get(f)
        if isinstance(v, str) and v.strip():
            data[f] = v.strip()
    if prev.get("version") and all(data[f] == prev.get(f) for f in IDEA_FIELDS):
        return prev                                   # nothing changed -> no new version
    version = int(prev.get("version") or 0) + 1
    data.update(version=version, missing=[f for f in IDEA_FIELDS if not data[f]],
                created_at=datetime.now(timezone.utc).isoformat(), note=note)
    db.execute("INSERT INTO ideas(version, data) VALUES (?, ?)", (version, json.dumps(data, ensure_ascii=False)))
    return data


def idea_query_text(idea: dict) -> str:
    """What is compared with the pain clusters: the problem, with the customer as context."""
    parts = [idea.get("problem") or "", f"({idea['target_customer']})" if idea.get("target_customer") else ""]
    return " ".join(p for p in parts if p).strip()


def needs_translation(text: str) -> bool:
    """True for text that is mostly not Latin script (the evidence and BGE-small are English)."""
    letters = [ch for ch in text if ch.isalpha()]
    return bool(letters) and sum(1 for ch in letters if not ch.isascii()) / len(letters) > 0.3


def english_query(llm: LLM | None, text: str) -> str | None:
    """English version of a non-English idea query (LLM, cached), or None when not needed or
    not possible. Tested on the book-idea data: the Chinese query put the 'duplicate copies'
    pain outside the top 3 by similarity; its English translation ranked it first (0.82)."""
    if llm is None or not needs_translation(text):
        return None
    try:
        return llm.json(Translation, M1_TRANSLATE_SYSTEM, text, purpose="m1_translate").english.strip()[:600] or None
    except Exception:  # noqa: BLE001
        return None


def idea_check(embedder: Embedder, db: Database, s: Settings, llm: LLM | None = None,
               n_similar: int = 15, n_top: int = 10, show: int = 8) -> dict:
    """verdict:
      supported            a same_problem cluster has no low_evidence flag
      weak_evidence        same_problem clusters exist but all are low_evidence
      no_matching_evidence none judged same_problem (a gap in this sample, not proof that
                           nobody has the problem)
      no_idea / no_problem_stated / no_scores   nothing to check yet
    Without an LLM, similarity >= idea_match_min is used as the match rule (rougher)."""
    idea = latest_idea(db)
    if not idea:
        return {"verdict": "no_idea"}
    if not idea.get("problem"):
        return {"verdict": "no_problem_stated", "idea_version": idea["version"]}
    from .m3_score import load_scores
    scores = load_scores(db)
    if not scores:
        return {"verdict": "no_scores", "idea_version": idea["version"]}
    q = idea_query_text(idea)
    q_en = english_query(llm, q)        # the clusters are English: match a translated query
    emb = embedder.embed([q_en or q] + [c["canonical_pain"] for c in scores])
    sims = {c["cluster_id"]: float(x) for c, x in zip(scores, cosine_sim(emb[0], emb[1:])[0])}
    by_sim = sorted(scores, key=lambda c: -sims[c["cluster_id"]])[:n_similar]
    cands = list({c["cluster_id"]: c for c in by_sim + scores[:n_top]}.values())

    judged, method = {}, "embedding"
    if llm is not None:
        listing = "\n".join(f"[{c['cluster_id']}] {c['canonical_pain']}" for c in cands)
        user = (f"IDEA\nTarget customer: {idea.get('target_customer') or 'unknown'}\n"
                f"Problem: {idea['problem']}\nSolution: {idea.get('solution') or 'unknown'}\n"
                + (f"(English: {q_en})\n" if q_en else "") + "\n"
                f"CLUSTERS\n{listing}")
        try:
            out = llm.json(IdeaMatch, M1_IDEA_MATCH_SYSTEM, user, purpose="m1_idea_match")
            ids = {c["cluster_id"] for c in cands}
            judged = {m.cluster_id: (m.relation, m.reason) for m in out.matches if m.cluster_id in ids}
            method = "llm"
        except StructureError:
            judged = {}
    if method == "embedding":
        judged = {c["cluster_id"]: ("same_problem" if sims[c["cluster_id"]] >= s.idea_match_min else "unrelated",
                                    f"similarity {sims[c['cluster_id']]:.2f}") for c in cands}

    rows = [{"cluster_id": c["cluster_id"], "canonical_pain": c["canonical_pain"],
             "relation": judged.get(c["cluster_id"], ("unrelated", "not judged"))[0],
             "reason": judged.get(c["cluster_id"], ("", ""))[1],
             "similarity": round(sims[c["cluster_id"]], 4), "evidence_score": c["evidence_score"],
             "evidence_rank": c["rank"], "n_authors": c["n_authors"], "flags": c["flags"]}
            for c in cands]
    hits = sorted((r for r in rows if r["relation"] == "same_problem"), key=lambda r: r["evidence_rank"])
    related = sorted((r for r in rows if r["relation"] == "related"), key=lambda r: r["evidence_rank"])
    if not hits:
        verdict = "no_matching_evidence"
    elif any("low_evidence" not in r["flags"] for r in hits):
        verdict = "supported"
    else:
        verdict = "weak_evidence"
    out = {"verdict": verdict, "idea_version": idea["version"], "query": q, "query_en": q_en, "method": method,
           "threshold": s.idea_match_min, "candidates": len(cands),
           "matched_cluster_ids": [r["cluster_id"] for r in hits],
           "related_cluster_ids": [r["cluster_id"] for r in related],
           "matched_authors": sum(r["n_authors"] for r in hits),
           "nearest": (hits + related)[:show]}
    db.put_json("meta", "key", "idea_check", out)
    return out


def pivot_idea(llm: LLM, idea: dict, direction: str, quotes: list[str] | None = None) -> dict:
    """The M11 pivot direction (or the founder's edit of it) as new idea fields. The problem is the
    direction itself; the LLM only restates it and adapts the solution minimally. If the call fails
    the direction becomes the problem and the rest is kept."""
    direction = " ".join(direction.split())[:400]
    user = (f"PREVIOUS IDEA\nTarget customer: {idea.get('target_customer') or 'unknown'}\n"
            f"Problem: {idea.get('problem') or 'unknown'}\nSolution: {idea.get('solution') or 'unknown'}\n\n"
            f"NEW DIRECTION (chosen by the founder): {direction}\n")
    if quotes:
        user += "\nEVIDENCE BEHIND THE DIRECTION (verbatim):\n" + "\n".join(f'- "{q[:300]}"' for q in quotes[:5])
    try:
        out = llm.json(IdeaPivot, M1_PIVOT_SYSTEM, user, purpose="m1_pivot")
        fields = {"target_customer": out.target_customer.strip() or idea.get("target_customer"),
                  "problem": out.problem.strip() or direction,
                  "solution": out.solution.strip() or idea.get("solution"), "changed": out.changed.strip()[:300]}
    except Exception:  # noqa: BLE001
        fields = {"target_customer": idea.get("target_customer"), "problem": direction,
                  "solution": idea.get("solution"), "changed": "problem replaced by the pivot direction"}
    return fields
