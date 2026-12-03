"""M2 auto-collect: fetch evidence for an idea when the database does not cover it.

Used by pipeline.validate(auto_collect=True) when the database is empty, or when the
idea check (M1) finds no well-supported cluster for the idea's problem.

  1. The LLM proposes WHERE to search: Hacker News queries, app-store search terms and an
     app category (SearchPlan). It states no facts.
  2. Code searches Google Play and the App Store for those terms; the apps found come from
     the store results, never from the LLM.
  3. Code fetches Hacker News posts and 1-3 star reviews of those apps and saves them
     (same collectors and table as `run.py collect`; source metadata written by code).
  4. Fewer than `autocollect_min_posts` posts found -> expand the terms and fetch one more
     round (at most `autocollect_max_rounds`). Still too few -> status "insufficient",
     which the report shows as "evidence coverage insufficient" instead of failing.

Network failures of a source are recorded with a plain-language message and the other
sources continue; the stage itself does not fail because a source is unreachable."""
from __future__ import annotations

import logging
import re
from collections.abc import Callable
from datetime import datetime, timezone

from . import m2_collect as col
from .config import Settings
from .db import Database
from .i18n import detect_lang
from .llm import LLM
from .prompts import M2_SEARCH_PLAN_SYSTEM
from .schemas import SearchPlan

log = logging.getLogger(__name__)
SOURCES = ("hackernews", "googleplay", "appstore")
HOSTS = {"hackernews": "hn.algolia.com", "googleplay": "play.google.com", "appstore": "itunes.apple.com",
         "search:googleplay": "play.google.com", "search:appstore": "itunes.apple.com"}
LABELS = {"en": {"hackernews": "Hacker News", "googleplay": "Google Play", "appstore": "App Store",
                 "search:googleplay": "Google Play app search", "search:appstore": "App Store app search"},
          "zh": {"hackernews": "Hacker News", "googleplay": "Google Play", "appstore": "App Store",
                 "store_search": "App 搜索"}}
KIND_TEXT = {
    "en": {"blocked": "blocked by the network policy or proxy (cannot reach {host})",
           "timeout": "timed out reaching {host}",
           "network": "network connection failed (cannot reach {host})",
           "rate_limited": "rate-limited by {host} (HTTP 429), try again later",
           "forbidden": "{host} refused the request (HTTP 403; often rate limiting or a blocked region), try again later",
           "http": "{host} returned an error ({detail})",
           "other": "failed ({detail})"},
    "zh": {"blocked": "被网络策略或代理拦截（无法访问 {host}）",
           "timeout": "访问 {host} 超时",
           "network": "网络连接失败（无法访问 {host}）",
           "rate_limited": "被 {host} 限流（HTTP 429），请稍后再试",
           "forbidden": "{host} 拒绝了请求（HTTP 403，通常是限流或地区限制），请稍后再试",
           "http": "{host} 返回错误（{detail}）",
           "other": "失败（{detail}）"},
}
SKIP_TEXT = {"en": "; skipped this round.", "zh": "，本轮跳过该来源。"}
ALL_FAILED = {"en": "No source could be reached. Check the network or proxy settings; the report "
                    "will say that evidence coverage is insufficient.",
              "zh": "所有来源都无法访问，请检查网络或代理设置；报告会注明证据覆盖不足。"}
INSUFFICIENT = {"en": "Evidence coverage insufficient: {n} posts found for this idea after {r} round(s) "
                      "(target {t}). Treat the findings as preliminary.",
                "zh": "证据覆盖不足：{r} 轮采集后只找到 {n} 条与该想法相关的帖子和评论（目标 {t} 条），结论仅供参考。"}


def classify_error(err: str) -> str:
    e = err.lower()
    if "no rule allows host" in e or "proxyerror" in e or "tunnel connection failed" in e or "407" in e:
        return "blocked"
    if "timed out" in e or "timeout" in e:
        return "timeout"
    if "429" in e or "too many requests" in e:
        return "rate_limited"
    if any(k in e for k in ("connectionerror", "connection refused", "connection reset", "max retries",
                            "name or service not known", "nodename nor servname", "failed to resolve",
                            "temporary failure in name resolution", "network is unreachable",
                            "remote end closed", "connection aborted")):
        return "network"
    if "403" in e or "forbidden" in e:
        return "forbidden"
    if re.search(r"\b[45]\d\d\b", e):
        return "http"
    return "other"


def explain(source: str, err: str, lang: str = "en") -> str:
    """One plain sentence for the progress view and the report."""
    lang = lang if lang in KIND_TEXT else "en"
    kind = classify_error(err)
    detail = re.sub(r"\s+", " ", err)[:120]
    text = KIND_TEXT[lang][kind].format(host=HOSTS.get(source, source), detail=detail)
    sep = "：" if lang == "zh" else ": "
    return f"{LABELS[lang].get(source, source)}{sep}{text}{SKIP_TEXT[lang]}"


def _clean_terms(terms: list[str], used: set[str], n: int) -> list[str]:
    out = []
    for t in terms:
        t = re.sub(r"\s+", " ", str(t)).strip(" \"'")[:60]
        if t and t.lower() not in used and t.lower() not in {x.lower() for x in out}:
            out.append(t)
    return out[:n]


def plan_search(llm: LLM, idea: dict, used: list[str], round_no: int) -> dict:
    """LLM: search terms only. Used terms are removed by code, so a repeat cannot sneak in."""
    user = (f"IDEA\nTarget customer: {idea.get('target_customer') or 'unknown'}\n"
            f"Problem: {idea.get('problem') or 'unknown'}\nSolution: {idea.get('solution') or 'unknown'}\n")
    if used:
        user += f"\nROUND {round_no} (expansion). PREVIOUSLY USED terms:\n" + "\n".join(f"- {u}" for u in used)
    plan = llm.json(SearchPlan, M2_SEARCH_PLAN_SYSTEM, user, purpose="m2_search_plan")
    seen = {u.lower() for u in used}
    return {"domain": plan.domain.strip()[:200],
            "hn_queries": _clean_terms(plan.hn_queries, seen, 5),
            "app_search_terms": _clean_terms(plan.app_search_terms, seen, 4),
            "app_category": plan.app_category.strip()[:40]}


def find_apps(terms: list[str], category: str, per_store: int, exclude: set[str]) -> tuple[dict, dict]:
    """Store search (code): {"googleplay": [{app_id, name, url, term}], "appstore": [...]}.
    The category is searched as one more term. Returns (apps, {store: first error})."""
    from . import m5_competitors as m5
    apps: dict[str, list[dict]] = {"googleplay": [], "appstore": []}
    errors: dict[str, str] = {}
    for term in terms + ([category] if category else []):
        before = len(m5.SEARCH_FAILURES)
        try:
            hits = m5.store_search(term, n=per_store)
        except Exception as e:  # noqa: BLE001
            errors.setdefault("googleplay", f"{type(e).__name__}: {e}")
            errors.setdefault("appstore", f"{type(e).__name__}: {e}")
            continue
        for f in m5.SEARCH_FAILURES[before:]:
            errors.setdefault(f["store"], f["error"])
        for h in hits:
            store = h.get("store")
            if store not in apps or h["app_id"] in exclude or len(apps[store]) >= per_store:
                continue
            exclude.add(h["app_id"])
            apps[store].append({"app_id": h["app_id"], "url": h.get("url", ""), "term": term,
                                "name": (h.get("snapshot") or "").split(".")[0][:80]})
    return apps, errors


def _record(db: Database, source: str, target: str, n: int, errs: list[dict]) -> None:
    col.record_run(db, f"auto:{source}", target, n, "; ".join(e["error"] for e in errs)[:300])


def auto_collect(llm: LLM, db: Database, s: Settings, idea: dict, reason: str = "",
                 progress: Callable[[dict], None] | None = None) -> dict:
    """Fetches posts for the idea; returns what was searched, per-source counts, plain-language
    errors and the coverage status. Writes meta 'evidence_coverage' for the report."""
    lang = detect_lang(str(idea.get("problem") or idea.get("solution") or ""))   # messages follow the idea
    target = s.autocollect_min_posts
    state = {"reason": reason, "status": "running", "round": 0, "max_rounds": s.autocollect_max_rounds,
             "target": target, "found": 0, "new_posts": 0, "domain": "", "category": "",
             "sources": {k: {"found": 0, "new": 0, "errors": 0} for k in SOURCES},
             "queries": [], "apps": [], "messages": [], "lang": lang}
    found: set[str] = set()
    used: list[str] = []
    seen_apps: set[str] = set()

    def tick(step: str) -> None:
        state["step"] = step
        if progress:
            progress(dict(state))

    for rnd in range(1, s.autocollect_max_rounds + 1):
        state["round"] = rnd
        tick("plan")
        plan = plan_search(llm, idea, used, rnd)
        state["domain"] = state["domain"] or plan["domain"]
        state["category"] = state["category"] or plan["app_category"]
        used += plan["hn_queries"] + plan["app_search_terms"]
        state["queries"].append({"round": rnd, **plan})

        tick("find_apps")
        apps, search_errs = find_apps(plan["app_search_terms"], plan["app_category"] if rnd == 1 else "",
                                      s.autocollect_apps_per_store, seen_apps)
        for store, err in search_errs.items():
            if not apps[store]:          # this store's search failed and found nothing
                state["sources"][store]["errors"] += 1
                state["messages"].append(explain(f"search:{store}", err, lang))
        state["apps"] += [{"store": k, "round": rnd, **a} for k, v in apps.items() for a in v]

        jobs = [("hackernews", ", ".join(plan["hn_queries"]),
                 lambda: col.collect_hn(s, plan["hn_queries"], s.autocollect_hn_per_query)),
                ("googleplay", ", ".join(a["app_id"] for a in apps["googleplay"]),
                 lambda: col.collect_play(s, [a["app_id"] for a in apps["googleplay"]],
                                          s.autocollect_reviews_per_star)),
                ("appstore", ", ".join(a["app_id"] for a in apps["appstore"]),
                 lambda: col.collect_apple(s, [a["app_id"] for a in apps["appstore"]],
                                           pages=s.autocollect_apple_pages))]
        for source, target_desc, fn in jobs:
            if not target_desc:
                continue
            tick(f"fetch:{source}")
            before = len(col.FAILURES)
            try:
                posts = fn()
            except Exception as e:  # noqa: BLE001  (a collector that raises instead of recording)
                col._fail(source, target_desc, e)
                posts = []
            errs = col.FAILURES[before:]
            new = col.save_posts(db, posts)
            ids = {p.item_id for p in posts} - found
            found |= ids
            src = state["sources"][source]
            src["found"] += len(ids)
            src["new"] += new
            src["errors"] += len(errs)
            state["new_posts"] += new
            state["found"] = len(found)
            if errs and not posts:      # the whole source failed: say why, once per round
                state["messages"].append(explain(source, errs[0]["error"], lang))
            _record(db, source, target_desc, len(posts), errs)
            tick(f"fetched:{source}")
        if len(found) >= target:
            break

    total_errors = sum(v["errors"] for v in state["sources"].values())
    if not found and total_errors:
        state["messages"].append(ALL_FAILED[lang])
    state["status"] = "sufficient" if len(found) >= target else "insufficient"
    if state["status"] == "insufficient":
        state["note"] = INSUFFICIENT[lang].format(n=len(found), r=state["round"], t=target)
    state["idea_version"] = idea.get("version")
    state["finished_at"] = datetime.now(timezone.utc).isoformat()
    state.pop("step", None)
    db.put_json("meta", "key", "evidence_coverage", state)
    if progress:
        progress(dict(state, step="done"))
    return state


def mark_covered(db: Database, idea: dict, verdict: str) -> dict:
    """The existing evidence already covers the idea: nothing fetched."""
    out = {"status": "covered", "reason": f"idea check: {verdict}", "idea_version": idea.get("version"),
           "found": 0, "new_posts": 0, "round": 0}
    db.put_json("meta", "key", "evidence_coverage", out)
    return out
