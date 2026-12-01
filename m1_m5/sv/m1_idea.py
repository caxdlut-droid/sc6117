"""M1 (idea part): the founder's own idea, versioned.

The plan's first layer asks the user for a profile AND an idea (target customer,
problem, solution). Every change creates a new IdeaVersion; earlier versions are kept,
so a report always says which idea version it checked. Fields the user did not give
stay null ("unknown"), never filled in by the model.

idea_check() compares the idea's problem statement with the M3 clusters (embedding
similarity) so the report can say whether the collected evidence supports THIS idea,
only weakly supports it, or does not cover it at all."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .config import Settings
from .db import Database
from .embed import Embedder, cosine_sim
from .llm import LLM
from .prompts import M1_IDEA_SYSTEM
from .schemas import IdeaExtraction

IDEA_FIELDS = ("target_customer", "problem", "solution")


def extract_idea(llm: LLM, text: str) -> dict:
    out = llm.json(IdeaExtraction, M1_IDEA_SYSTEM, "Founder wrote:\n" + text, purpose="m1_idea")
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


def idea_check(embedder: Embedder, db: Database, s: Settings, top: int = 5) -> dict:
    """Which scored clusters match the idea's problem, and what that says about support.

    verdict:
      supported           a matching cluster has no low_evidence flag
      weak_evidence       matches exist but all are flagged low_evidence
      no_matching_evidence nothing above the similarity threshold (the sample does not
                          cover this problem; not proof that nobody has it)
      no_idea / no_problem_stated / no_scores  nothing to check yet"""
    idea = latest_idea(db)
    if not idea:
        return {"verdict": "no_idea"}
    q = idea_query_text(idea)
    if not idea.get("problem"):
        return {"verdict": "no_problem_stated", "idea_version": idea["version"]}
    from .m3_score import load_scores
    scores = load_scores(db)
    if not scores:
        return {"verdict": "no_scores", "idea_version": idea["version"]}
    pains = [c["canonical_pain"] for c in scores]
    emb = embedder.embed([q] + pains)
    sims = cosine_sim(emb[0], emb[1:])[0]
    ranked = sorted(zip(scores, sims), key=lambda t: -float(t[1]))
    matches = [{"cluster_id": c["cluster_id"], "canonical_pain": c["canonical_pain"],
                "similarity": round(float(sim), 4), "evidence_score": c["evidence_score"],
                "evidence_rank": c["rank"], "n_authors": c["n_authors"], "flags": c["flags"]}
               for c, sim in ranked[:top]]
    hits = [m for m in matches if m["similarity"] >= s.idea_match_min]
    if not hits:
        verdict = "no_matching_evidence"
    elif any("low_evidence" not in m["flags"] for m in hits):
        verdict = "supported"
    else:
        verdict = "weak_evidence"
    out = {"verdict": verdict, "idea_version": idea["version"], "query": q,
           "threshold": s.idea_match_min, "matched_cluster_ids": [m["cluster_id"] for m in hits],
           "nearest": matches}
    db.put_json("meta", "key", "idea_check", out)
    return out
