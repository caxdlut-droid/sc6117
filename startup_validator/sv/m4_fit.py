"""M4 Fit matcher: embedding pre-filter, then a rubric where every score must cite
text from the founder profile (verified in code, like M2 quotes)."""
from __future__ import annotations

import json

from .config import Settings
from .core.clustering import cosine_sim
from .core.textutil import verify_quote
from .db import Database
from .llm import LLM
from .m1_profile import load_profile, profile_text
from .prompts import M4_SYSTEM
from .schemas import FitAssessment

DIMS = ("skills", "budget", "time", "channel")


def run_fit(llm: LLM, db: Database, s: Settings, require_qualified: bool = False) -> list[dict]:
    profile = load_profile(db)
    ptext = profile_text(profile)
    scores = [json.loads(r["data"]) for r in db.query("SELECT data FROM scores")]
    if require_qualified:
        scores = [x for x in scores if x["qualifies"]]
    scores.sort(key=lambda x: x["evidence_score"], reverse=True)
    cands = scores[:s.fit_candidates]
    if not cands:
        raise SystemExit("No scored clusters to match (or none qualify). Run score first.")
    emb = llm.embed([ptext] + [c["canonical_pain"] for c in cands])
    sims = cosine_sim(emb[0], emb[1:])[0]
    for c, sim in zip(cands, sims):
        c["profile_similarity"] = float(sim)
    shortlist = sorted(cands, key=lambda c: c["profile_similarity"], reverse=True)[:s.fit_llm_top]

    results = []
    db.execute("DELETE FROM fit_results")
    for c in shortlist:
        user = (f"FOUNDER PROFILE:\n{ptext}\n\nCUSTOMER PAIN POINT:\n{c['canonical_pain']}\n\n"
                f"Evidence: {c['n_authors']} independent authors on {c['n_platforms']} platform(s).")
        a = llm.parse(FitAssessment, M4_SYSTEM, user, model=s.model_main)
        dims, notes = {}, []
        for d in DIMS:
            part = getattr(a, d)
            score = int(part.score)
            if score > 0:
                ok = bool(part.profile_evidence) and verify_quote(ptext, part.profile_evidence)[0]
                if not ok:
                    notes.append(f"{d}: score {score} -> 0 (citation not found in profile)")
                    score = 0
            dims[d] = {"score": score, "profile_evidence": part.profile_evidence, "reason": part.reason}
        fit = sum(v["score"] for v in dims.values()) / (2 * len(DIMS))
        results.append({
            "cluster_id": c["cluster_id"], "canonical_pain": c["canonical_pain"],
            "evidence_score": c["evidence_score"], "fit_score": round(fit, 3),
            "combined": round(c["evidence_score"] * fit, 2),
            "profile_similarity": round(c["profile_similarity"], 3),
            "dimensions": dims, "missing": a.missing,
            "solution_concept": a.solution_concept, "mvp_test": a.mvp_test,
            "flags": c["flags"], "qualifies": c["qualifies"], "citation_downgrades": notes})
    results.sort(key=lambda r: r["combined"], reverse=True)
    for rank, r in enumerate(results, 1):
        r["rank"] = rank
        db.put_json("fit_results", "cluster_id", r["cluster_id"], r)
    return results
