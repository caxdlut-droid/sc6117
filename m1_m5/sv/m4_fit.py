"""M4 Fit Matcher.
Workflow: take M3 top-N pains -> embedding pre-filter against the M1 profile vector ->
LLM rubric (skills, budget, time, channel) -> fit_score, reasons and "what is missing".
combined = evidence_score x fit_score; output top 3-5.

Anti-flattery guardrail: a dimension scored above 0 must cite text that really appears
in the founder profile; otherwise it is reset to 0 and the reset is recorded."""
from __future__ import annotations

from .config import Settings
from .db import Database
from .embed import Embedder, cosine_sim
from .llm import LLM, StructureError
from .m1_profile import load_profile
from .m3_score import load_scores
from .prompts import M4_SYSTEM
from .schemas import FitAssessment
from .textutil import quote_ok

DIMS = ("skills", "budget", "time", "channel")


def assess(llm: LLM, profile_txt: str, cluster: dict) -> dict:
    user = (f"FOUNDER PROFILE:\n{profile_txt}\n\nCUSTOMER PAIN POINT:\n{cluster['canonical_pain']}\n\n"
            f"Evidence: {cluster['n_authors']} independent authors on {cluster['n_platforms']} platform(s).")
    a: FitAssessment = llm.json(FitAssessment, M4_SYSTEM, user, purpose="m4_fit")
    dims, resets = {}, []
    for d in DIMS:
        part = getattr(a, d)
        score = int(part.score)
        if score > 0 and not (part.profile_evidence and quote_ok(profile_txt, part.profile_evidence)):
            resets.append(f"{d}: {score} -> 0 (citation not found in profile)")
            score = 0
        dims[d] = {"score": score, "profile_evidence": part.profile_evidence, "reason": part.reason}
    fit = sum(v["score"] for v in dims.values()) / (2 * len(DIMS))
    return {"dimensions": dims, "fit_score": round(fit, 3), "missing": a.missing,
            "solution_concept": a.solution_concept, "citation_resets": resets}


def run_fit(llm: LLM, embedder: Embedder, db: Database, s: Settings,
            only_qualified: bool = False) -> list[dict]:
    profile, profile_vec = load_profile(db)
    ptxt = profile["profile_text"]
    scores = load_scores(db)
    if only_qualified:
        scores = [x for x in scores if "low_evidence" not in x["flags"]]
    cands = scores[:s.fit_top_n]
    if not cands:
        raise SystemExit("No scored clusters to match. Run score first.")
    # Embedding pre-filter against the M1 profile vector. The TF-IDF fallback is fitted
    # per call, so in that mode the profile is re-embedded together with the pains.
    pains = [c["canonical_pain"] for c in cands]
    if s.embed_backend == "tfidf":
        emb = embedder.embed([ptxt] + pains)
        sims = cosine_sim(emb[0], emb[1:])[0]
    else:
        sims = cosine_sim(profile_vec, embedder.embed(pains))[0]
    for c, sim in zip(cands, sims):
        c["profile_similarity"] = round(float(sim), 4)
    shortlist = sorted(cands, key=lambda c: (-c["profile_similarity"], c["rank"]))[:s.fit_llm_top]

    results = []
    for c in shortlist:
        base = {"cluster_id": c["cluster_id"], "canonical_pain": c["canonical_pain"],
                "evidence_score": c["evidence_score"], "evidence_rank": c["rank"],
                "profile_similarity": c["profile_similarity"], "flags": c["flags"],
                "missing_profile_fields": profile.get("missing", [])}
        try:
            fit = assess(llm, ptxt, c)
        except StructureError as e:
            results.append({**base, "status": "structure_error", "error": str(e)[:300],
                            "fit_score": 0.0, "combined": 0.0})
            continue
        results.append({**base, **fit, "status": "ok",
                        "combined": round(c["evidence_score"] * fit["fit_score"], 2)})
    results.sort(key=lambda r: (-r["combined"], r["cluster_id"]))
    db.execute("DELETE FROM fit_results")
    for rank, r in enumerate(results, 1):
        r["rank"] = rank
        r["selected"] = rank <= s.fit_output and r["status"] == "ok"
        db.put_json("fit_results", "cluster_id", r["cluster_id"], r)
    return results


def load_fits(db: Database, selected_only: bool = False) -> list[dict]:
    rows = sorted(db.all_json("fit_results"), key=lambda r: r["rank"])
    return [r for r in rows if r.get("selected")] if selected_only else rows
