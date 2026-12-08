"""M2 probe: the agent step after the first analysis.

The LLM reads a compact evidence summary (numbers computed by code: authors, platforms,
payment signals, flags, the target users quoted in each pain, the idea check) and proposes
at most `probe_max_questions` open questions, each with where to search. Code:
  1. checks the questions (kind from a fixed list, cluster ids that exist, search terms
     cleaned, subreddits and Stack Exchange sites checked) and fetches posts for each one
     with the same collectors as auto-collect (m2_autocollect.fetch_round);
  2. lets the pipeline re-run extract, cluster, score and the idea check on the new posts;
  3. answers each question from the accepted pain items that came from ITS posts only:
     no such item -> "no evidence found" (no LLM call); otherwise the LLM answers from those
     verified quotes and may cite only their ids (others are dropped by code; none left ->
     "inconclusive").
The result is saved as meta 'probes' and shown in the report and the progress view."""
from __future__ import annotations

import json
import logging
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timezone

from .config import Settings
from .db import Database
from .i18n import detect_lang
from .llm import LLM
from .m1_idea import latest_idea
from .m2_extract import accepted_items
from .prompts import M2_PROBE_ANSWER_SYSTEM, M2_PROBE_SYSTEM
from .schemas import ProbeAnswer, ProbePlan

log = logging.getLogger(__name__)
NO_EVIDENCE = {"en": "No new post about this question passed the pain-point check.",
               "zh": "没有找到与这个问题相关、并通过痛点校验的新帖子。"}


def evidence_summary(db: Database, top: int = 6) -> tuple[str, set[str]]:
    """Text for the planner (numbers by code) and the cluster ids it may refer to."""
    from .m3_score import load_scores
    idea = latest_idea(db) or {}
    items = {it["item_id"]: it for it in accepted_items(db)}
    members = {c["cluster_id"]: json.loads(c["member_ids"]) for c in db.query("SELECT * FROM clusters")}
    ic = db.get_json("meta", "key", "idea_check") or {}
    cov = db.get_json("meta", "key", "evidence_coverage") or {}
    L = ["IDEA", f"Target customer: {idea.get('target_customer') or 'unknown'}",
         f"Problem: {idea.get('problem') or 'unknown'}", f"Solution: {idea.get('solution') or 'unknown'}", "",
         f"IDEA CHECK: {ic.get('verdict', 'unknown')}; matched pains {ic.get('matched_cluster_ids') or []}; "
         f"{ic.get('matched_authors', 0)} authors state the idea's problem.", ""]
    if cov.get("sources"):
        L.append("SOURCES SEARCHED: " + ", ".join(f"{k} {v.get('found', 0)} posts" for k, v in cov["sources"].items()))
        L.append("")
    # Complaints about one existing app (subject "product") are competitor gaps, not the idea's
    # problem: they are left out, so no follow-up question is spent on an app's bugs or paywall.
    from .m3_score import is_product
    scores = load_scores(db)
    pains = [sc for sc in scores if not is_product(sc)] or scores
    left_out = len(scores) - len(pains) if pains is not scores else 0
    L.append(f"TOP PAINS (of {len(members)} clusters"
             + (f"; {left_out} complaints about one existing app left out: they are competitor gaps)" if left_out
                else ")"))
    ids = set()
    for sc in pains[:top]:
        cid = sc["cluster_id"]
        ids.add(cid)
        users = Counter((items[i]["extraction"].get("target_user") or "unknown").strip().lower()
                        for i in members.get(cid, []) if i in items)
        dates = sorted(d for d in ((items[i].get("post_date") or "") for i in members.get(cid, []) if i in items) if d)
        plats = Counter(items[i]["platform"] for i in members.get(cid, []) if i in items)
        pb = sc.get("payment_breakdown") or {}
        L.append(f"- {cid}: {sc['canonical_pain']}\n  authors {sc['n_authors']}, platforms "
                 f"{dict(plats)}, evidence score {sc['evidence_score']}, flags {sc.get('flags') or []}\n"
                 f"  payment: paying {pb.get('already_paying', 0)}, would pay {pb.get('stated_wtp', 0)}, "
                 f"indirect {pb.get('indirect', 0)}; dates {dates[0][:7] if dates else '-'} to "
                 f"{dates[-1][:7] if dates else '-'}\n  target users: "
                 + "; ".join(f"{u} ({n})" for u, n in users.most_common(4)))
    return "\n".join(L), ids


def plan_probes(llm: LLM, db: Database, s: Settings) -> list[dict]:
    from . import m2_web as web
    from .m2_autocollect import _clean_subs, _clean_terms
    summary, ids = evidence_summary(db)
    user = summary + f"\n\nSTACK EXCHANGE SITES: {', '.join(web.SE_SITES)}"
    plan = llm.json(ProbePlan, M2_PROBE_SYSTEM.format(n=s.probe_max_questions), user, purpose="m2_probe_plan")
    out = []
    for q in plan.questions:
        terms = {"hn_queries": _clean_terms(q.hn_queries, set(), 3),
                 "subreddits": _clean_subs(q.subreddits, 3),
                 "stackexchange_sites": [x for x in dict.fromkeys(v.strip().lower() for v in q.stackexchange_sites)
                                         if x in web.SE_SITES][:2],
                 "web_queries": _clean_terms(q.web_queries, set(), 3)}
        if not q.question.strip() or not any(terms.values()):
            continue
        out.append({"id": f"Q{len(out) + 1}", "question": q.question.strip()[:300], "kind": q.kind,
                    "why": q.why.strip()[:300], "cluster_ids": [c for c in q.cluster_ids if c in ids], **terms})
        if len(out) >= s.probe_max_questions:
            break
    return out


def run_probes(llm: LLM, db: Database, s: Settings,
               progress: Callable[[dict], None] | None = None) -> dict:
    """Plans the questions and fetches posts for each. Planning or a source failing never
    fails the validation: the state says what happened."""
    from .m2_autocollect import SOURCE_MIX, fetch_round
    idea = latest_idea(db) or {}
    lang = detect_lang(str(idea.get("problem") or idea.get("solution") or ""))
    cov = db.get_json("meta", "key", "evidence_coverage") or {}
    mix = tuple(x for x in SOURCE_MIX.get(cov.get("idea_type") or "app", SOURCE_MIX["app"])
                if x not in ("googleplay", "appstore"))       # store reviews cannot be aimed at a question
    state = {"status": "running", "questions": [], "new_posts": 0, "messages": [], "lang": lang,
             "idea_version": idea.get("version")}

    def tick(step: str) -> None:
        state["step"] = step
        if progress:
            progress(dict(state))

    tick("plan")
    try:
        qs = plan_probes(llm, db, s)
    except Exception as e:  # noqa: BLE001
        log.warning("probe planning failed: %s", e)
        state.update(status="failed", error=str(e)[:300])
        qs = []
    seen_urls = {pg["url"] for pg in cov.get("pages") or []}
    for q in qs:
        q.update(collected=0, new=0, item_ids=[], sources={})
        state["questions"].append(q)
        tick(f"fetch:{q['id']}")
        got = fetch_round(db, s, q, mix, {}, seen_urls, lang)
        ids = set()
        for name, st in got["sources"].items():
            ids |= st["ids"]
            q["sources"][name] = {"found": len(st["ids"]), "new": st["new"], "errors": st["errors"]}
            q["new"] += st["new"]
        q["item_ids"] = sorted(ids)
        q["collected"] = len(ids)
        q["pages"] = [pg for pg in got["pages"] if pg["posts"]]
        q["reused_at"] = got["reused_at"]
        state["new_posts"] += q["new"]
        state["messages"] += got["messages"]
    if state["status"] == "running":
        state["status"] = "collected" if qs else "nothing_to_check"
    state.pop("step", None)
    db.put_json("meta", "key", "probes", state)
    if progress:
        progress(dict(state, step="done"))
    return state


def answer_probes(llm: LLM, db: Database, s: Settings) -> dict:
    """Answers each question from the accepted items of its own posts (after re-analysis)."""
    state = db.get_json("meta", "key", "probes") or {}
    lang = state.get("lang", "en")
    items = {it["item_id"]: it for it in accepted_items(db)}
    cluster_of = {}
    for c in db.query("SELECT cluster_id, canonical_pain, member_ids FROM clusters"):
        for i in json.loads(c["member_ids"]):
            cluster_of[i] = (c["cluster_id"], c["canonical_pain"])
    for q in state.get("questions") or []:
        mine = [items[i] for i in q.get("item_ids", []) if i in items]
        q["accepted"] = len(mine)
        q["clusters"] = [{"cluster_id": cid, "canonical_pain": pain, "items": n} for (cid, pain), n in
                         Counter(cluster_of[it["item_id"]] for it in mine if it["item_id"] in cluster_of).most_common(5)]
        if not mine:
            q.update(status="no_evidence", answer=NO_EVIDENCE[lang], cited=[])
            continue
        shown = mine[:20]
        user = (f"QUESTION: {q['question']}\nWHY IT WAS ASKED: {q['why']}\n\nITEMS\n" + "\n".join(
            f"[{it['item_id']}] ({it['platform']}, {it.get('post_date') or 'no date'}; user: "
            f"{it['extraction'].get('target_user') or '-'}) \"{it['extraction']['quote']}\"" for it in shown)
            + f"\n\nAnswer in {'Chinese' if lang == 'zh' else 'English'}.")
        try:
            a = llm.json(ProbeAnswer, M2_PROBE_ANSWER_SYSTEM, user, purpose="m2_probe_answer")
        except Exception as e:  # noqa: BLE001
            q.update(status="failed", answer=str(e)[:200], cited=[])
            continue
        allowed = {it["item_id"] for it in shown}
        cited = [i for i in dict.fromkeys(a.item_ids) if i in allowed]
        status = a.status if cited else "inconclusive"
        q.update(status=status, answer=a.answer.strip()[:600], cited=[
            {"item_id": i, "quote": items[i]["extraction"]["quote"], "source_url": items[i]["source_url"],
             "platform": items[i]["platform"]} for i in cited])
    state["status"] = "answered" if state.get("questions") else state.get("status", "nothing_to_check")
    state["answered_at"] = datetime.now(timezone.utc).isoformat()
    db.put_json("meta", "key", "probes", state)
    return {"questions": [{k: q.get(k) for k in ("id", "status", "collected", "accepted")}
                          for q in state.get("questions") or []]}
