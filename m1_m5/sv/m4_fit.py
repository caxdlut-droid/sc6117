"""M4 Fit Matcher.
Workflow: take M3 top-N pains -> embedding pre-filter against the M1 profile vector ->
LLM rubric (skills, budget, time, channel) -> fit_score, reasons and "what is missing".
combined = evidence_score x fit_score; output top 3-5.

Shortlist: by default the M3 top-12 by evidence all go to the rubric (fit_evidence_top);
embedding similarity to the profile is recorded but never filters, because on real data
the strongest pain (free-tier paywall, 185 authors) was dropped by the pre-filter.

Team prompt: the LLM proposes the leanest MVP for the founder's stack and channels
(web app / PWA / Telegram bot before native mobile), estimates build hours, and scores
skills, budget, time, channel 0-4. fit_score = sum / 16. Checks in code:
  * cited_from_profile must appear in the profile, else that score -> 0;
  * available hours = hours_per_week x 8 is computed in code; if the estimate exceeds it,
    the time score is capped at 2 ("moderate gap");
  * native_mobile without a stated native-API reason is flagged.

Anti-flattery guardrail: a dimension scored above 0 must cite text that really appears
in the founder profile; otherwise it is reset to 0 and the reset is recorded."""
from __future__ import annotations

from .config import Settings
from .db import Database
from .embed import Embedder, cosine_sim
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .llm import LLM, StructureError
from .m1_profile import load_profile
from .m2_extract import accepted_items
from .m3_score import is_product, load_scores
from .prompts import M4_SYSTEM
from .schemas import FitAssessment
from .textutil import quote_ok

DIMS = ("skills", "budget", "time", "channel")
MAX_SCORE = 4


def pain_context(cluster: dict, items: dict[str, dict], n_quotes: int = 5) -> str:
    """Who reports the pain and what they say: lets the rubric differ between pains."""
    users = Counter(items[e["item_id"]]["extraction"]["target_user"].strip().lower()
                    for e in cluster["evidence"] if e["item_id"] in items
                    and items[e["item_id"]]["extraction"]["target_user"].strip())
    platforms = Counter(e["platform"] for e in cluster["evidence"])
    quotes = "\n".join(f'- "{e["quote"][:200]}"' for e in cluster["evidence"][:n_quotes])
    return (f"Reported by (target_user as extracted, count): "
            f"{', '.join(f'{u} ({n})' for u, n in users.most_common(5)) or 'unknown'}\n"
            f"Platforms: {', '.join(f'{p} ({n})' for p, n in platforms.most_common())}\n"
            f"Representative quotes:\n{quotes}")


BUILD_WEEKS = 8
TIME_CAP_WHEN_OVER = 2


def available_hours(profile: dict) -> float | None:
    h = profile.get("hours_per_week")
    return None if h is None else float(h) * BUILD_WEEKS


def _meaningful(x: str) -> bool:
    """A fragment like '10' or 'a' matches almost any profile, so it cannot prove anything:
    a citation (or each part of a joined citation) needs >= 4 characters and a letter."""
    x = x.strip()
    return len(x) >= 4 and any(ch.isalpha() for ch in x)


def cited_ok(profile_block: str, cited: str) -> bool:
    """A citation is accepted if it appears in the profile block as a whole, or if it joins
    several facts with ';' or ',' and every part appears in the block. Each piece must be
    meaningful (see _meaningful), so bare numbers or single words do not pass."""
    cited = (cited or "").strip()
    if not cited:
        return False
    if _meaningful(cited) and quote_ok(profile_block, cited):
        return True
    for sep in (";", ","):
        parts = [x.strip() for x in cited.split(sep) if x.strip()]
        if len(parts) > 1 and all(_meaningful(x) and quote_ok(profile_block, x) for x in parts):
            return True
    return False


def profile_block(profile_txt: str, avail: float | None) -> str:
    """Profile as shown to the LLM, including the build time computed in code."""
    return (f"{profile_txt}\nAvailable build time: {'unknown' if avail is None else f'{avail:g} hours'} "
            f"(hours_per_week * {BUILD_WEEKS} weeks)")


CITE_RETRY = ("\n\nNOTE: in your previous answer some cited_from_profile values were not found in the "
              "FOUNDER PROFILE. Copy each one character for character from the profile lines above "
              "(for example 'Budget (SGD): 1000.0'); never paraphrase or summarise them.")


def _checked(a: FitAssessment, block: str) -> tuple[dict, list[str]]:
    """Scores per dimension; a score above 0 whose citation is not in the profile becomes 0."""
    dims, notes = {}, []
    for d in DIMS:
        part = getattr(a, d)
        score = int(part.score)
        if score > 0 and not cited_ok(block, part.cited_from_profile):
            notes.append(f"{d}: {score} -> 0 (citation not found in profile)")
            score = 0
        dims[d] = {"score": score, "cited_from_profile": part.cited_from_profile,
                   "reasoning": part.reasoning}
    return dims, notes


def assess(llm: LLM, profile_txt: str, cluster: dict, context: str = "",
           avail: float | None = None) -> dict:
    block = profile_block(profile_txt, avail)
    user = (f"FOUNDER PROFILE (structured):\n{block}\n\n"
            f"VALIDATED PAIN-POINT CLUSTER:\n{cluster['canonical_pain']}\n"
            f"Evidence: {cluster['n_authors']} independent authors on {cluster['n_platforms']} platform(s).\n"
            f"{context}")
    a: FitAssessment = llm.json(FitAssessment, M4_SYSTEM, user, purpose="m4_fit")
    dims, notes = _checked(a, block)
    if notes:
        # Models sometimes paraphrase the profile ("Founder has 3 years of Python") instead of copying
        # it; one retry with the rule restated usually fixes that. The answer with fewer resets is kept.
        try:
            b: FitAssessment = llm.json(FitAssessment, M4_SYSTEM, user + CITE_RETRY, purpose="m4_fit_retry")
            dims_b, notes_b = _checked(b, block)
            if len(notes_b) < len(notes):
                a, dims, notes = b, dims_b, notes_b
        except Exception:  # noqa: BLE001 - keep the first answer
            pass
    over = avail is not None and a.estimated_build_hours > avail
    if over and dims["time"]["score"] > TIME_CAP_WHEN_OVER:
        notes.append(f"time: {dims['time']['score']} -> {TIME_CAP_WHEN_OVER} "
                     f"(estimate {a.estimated_build_hours} h > available {avail:g} h)")
        dims["time"]["score"] = TIME_CAP_WHEN_OVER
    mvp = a.mvp_proposal.model_dump()
    if mvp["form_factor"] == "native_mobile" and not mvp["native_required_reason"].strip():
        notes.append("mvp: native_mobile chosen without a native-API reason")
    fit = sum(v["score"] for v in dims.values()) / (MAX_SCORE * len(DIMS))
    return {"dimensions": dims, "fit_exact": fit, "fit_score": round(fit, 3), "missing": a.missing,
            "mvp_proposal": mvp, "solution_concept": mvp["description"],
            "estimated_build_hours": a.estimated_build_hours, "available_hours": avail,
            "hours_gap": None if avail is None else round(a.estimated_build_hours - avail, 1),
            "citation_resets": [n for n in notes if "citation" in n], "adjustments": notes}


def select_shortlist(cands: list[dict], evidence_top: int, llm_top: int) -> list[dict]:
    """Clusters sent to the LLM rubric. cands are in evidence-rank order and carry
    profile_similarity. With evidence_top > 0 the top clusters by evidence are taken as
    they are, so a strong pain is never dropped for being far from the profile in
    embedding space. With evidence_top = 0 the workflow's embedding pre-filter is used.
    Either way clusters about the user's own problem come before complaints about one
    existing product (subject "product", see m3_score.classify_subjects)."""
    if evidence_top > 0:
        return sorted(cands, key=lambda c: (not c.get("_relevant", True), is_product(c), c["rank"]))[:evidence_top]
    return sorted(cands, key=lambda c: (not c.get("_relevant", True), is_product(c), -c["profile_similarity"],
                                        c["rank"]))[:llm_top]


def run_fit(llm: LLM, embedder: Embedder, db: Database, s: Settings,
            only_qualified: bool = False) -> list[dict]:
    profile, profile_vec = load_profile(db)
    ptxt = profile["profile_text"]
    items = {it["item_id"]: it for it in accepted_items(db)}
    scores = load_scores(db)
    if only_qualified:
        scores = [x for x in scores if "low_evidence" not in x["flags"]]
    # Relation of each cluster to the founder's idea (from the idea check). When the idea was
    # checked, clusters it judged same_problem or related come first and only they become main
    # pains: an unrelated strong cluster (another industry, another task) never fills a slot.
    idea = db.get_json("meta", "key", "idea_check") or {}
    checked = "matched_cluster_ids" in idea
    relation = {**{c: "related" for c in idea.get("related_cluster_ids", [])},
                **{c: "same_problem" for c in idea.get("matched_cluster_ids", [])}}
    relevant = lambda c: not checked or c["cluster_id"] in relation  # noqa: E731
    scores = sorted(scores, key=lambda c: (not relevant(c), is_product(c), c["rank"]))   # the user's own problems first
    cands = scores[:max(s.fit_top_n, s.fit_evidence_top)]
    if not cands:
        raise SystemExit("No scored clusters to match. Run score first.")
    # Similarity to the M1 profile vector is computed for every candidate and recorded.
    # The TF-IDF fallback is fitted per call, so there the profile is re-embedded too.
    pains = [c["canonical_pain"] for c in cands]
    if s.embed_backend == "tfidf":
        emb = embedder.embed([ptxt] + pains)
        sims = cosine_sim(emb[0], emb[1:])[0]
    else:
        sims = cosine_sim(profile_vec, embedder.embed(pains))[0]
    for c, sim in zip(cands, sims):
        c["profile_similarity"] = round(float(sim), 4)
        c["_relevant"] = relevant(c)
    shortlist = select_shortlist(cands, s.fit_evidence_top, s.fit_llm_top)
    # Clusters matching the founder's own idea are always assessed, even outside the top-N.
    have = {c["cluster_id"] for c in shortlist}
    for c in scores:
        if c["cluster_id"] in idea.get("matched_cluster_ids", []) and c["cluster_id"] not in have:
            c.setdefault("profile_similarity", None)
            shortlist.append(c)

    def one(c: dict) -> dict:
        base = {"cluster_id": c["cluster_id"], "canonical_pain": c["canonical_pain"],
                "evidence_score": c["evidence_score"], "evidence_rank": c["rank"],
                "profile_similarity": c.get("profile_similarity"), "flags": c["flags"],
                "matches_idea": c["cluster_id"] in idea.get("matched_cluster_ids", []),
                "subject": c.get("subject", "problem"),
                "idea_relation": relation.get(c["cluster_id"], "unrelated") if checked else None,
                "missing_profile_fields": profile.get("missing", [])}
        try:
            fit = assess(llm, ptxt, c, pain_context(c, items), available_hours(profile))
        except StructureError as e:
            return {**base, "status": "structure_error", "error": str(e)[:300], "fit_score": 0.0, "combined": 0.0}
        exact = fit.pop("fit_exact")
        return {**base, **fit, "status": "ok", "combined": round(c["evidence_score"] * exact, 2)}

    # Each cluster is assessed on its own: in parallel, results in shortlist order.
    with ThreadPoolExecutor(max_workers=max(1, min(s.workers, len(shortlist)))) as ex:
        results = list(ex.map(one, shortlist))
    # The user's own problems first; a complaint about one existing product is shown as a main pain
    # only when it states the founder's idea or when no problem cluster could be assessed.
    # A cluster that states the founder's idea with enough evidence comes first: the report is about
    # that idea, so its pain must not sink below unrelated ones (e.g. after a weak fit score).
    strong = lambda r: r.get("matches_idea", False) and "low_evidence" not in r["flags"]  # noqa: E731
    rel = lambda r: r.get("idea_relation") is None or r["idea_relation"] != "unrelated"  # noqa: E731
    results.sort(key=lambda r: (not strong(r), not rel(r), is_product(r), -r["combined"], r["cluster_id"]))
    any_problem = any(not is_product(r) and r["status"] == "ok" for r in results)
    any_related = any(rel(r) and r["status"] == "ok" for r in results)
    db.execute("DELETE FROM fit_results")
    for rank, r in enumerate(results, 1):
        r["rank"] = rank
        strong_idea_match = strong(r)
        shown = ((not is_product(r) or not any_problem or r.get("matches_idea", False))
                 and (rel(r) or not any_related))     # nothing related at all: show the strongest instead
        r["selected"] = ((rank <= s.fit_output and shown) or strong_idea_match) and r["status"] == "ok"
        db.put_json("fit_results", "cluster_id", r["cluster_id"], r)
    return results


def load_fits(db: Database, selected_only: bool = False) -> list[dict]:
    rows = sorted(db.all_json("fit_results"), key=lambda r: r["rank"])
    return [r for r in rows if r.get("selected")] if selected_only else rows
