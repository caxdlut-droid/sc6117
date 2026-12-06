"""M2 auto-collect: fetch evidence for an idea when the database does not cover it.

Used by pipeline.validate(auto_collect=True) when the database is empty, or when the
idea check (M1) finds no well-supported cluster for the idea's problem.

  1. The LLM proposes WHERE to search (SearchPlan): the idea type, Hacker News queries,
     app-store terms and category, subreddits, Stack Exchange sites and web queries. It
     states no facts. Code checks every choice (idea type and Stack Exchange sites from fixed
     lists, subreddit names by pattern) and drops repeated terms.
  2. The idea type picks the source mix (SOURCE_MIX): app ideas keep the app stores; B2B,
     local, hardware and marketplace ideas lean on Reddit, Stack Exchange and the web.
  3. Code finds the apps (store search), then fetches Hacker News posts, 1-3 star reviews,
     Reddit posts (only with a free Reddit API key), Stack Exchange questions and the pages a
     web search found (m2_web: search snippets are never evidence, only fetched page text).
     All are saved with the same collectors and table as `run.py collect`.
  4. Fewer than `autocollect_min_posts` posts found -> expand the terms and fetch one more
     round (at most `autocollect_max_rounds`). Still too few -> status "insufficient",
     which the report shows as "evidence coverage insufficient" instead of failing.

Network failures of a source are recorded with a plain-language message and the other
sources continue; the stage itself does not fail because a source is unreachable."""
from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from . import m2_collect as col
from .config import Settings
from .db import Database
from .i18n import detect_lang
from .llm import LLM
from .prompts import M2_SEARCH_PLAN_SYSTEM
from .textutil import sha256_tag
from .schemas import SearchPlan
from . import m2_web as web

log = logging.getLogger(__name__)
SOURCES = ("hackernews", "googleplay", "appstore", "reddit", "stackexchange", "web")
IDEA_TYPES = ("app", "b2b", "local", "hardware", "marketplace")
SOURCE_MIX = {   # which sources each idea type searches (code decides, from the LLM's idea_type)
    "app": ("hackernews", "googleplay", "appstore", "reddit", "stackexchange", "web"),
    "b2b": ("hackernews", "reddit", "stackexchange", "web"),
    "local": ("reddit", "stackexchange", "web"),
    "hardware": ("reddit", "hackernews", "stackexchange", "web"),
    "marketplace": ("reddit", "hackernews", "googleplay", "appstore", "web"),
}
HOSTS = {"hackernews": "hn.algolia.com", "googleplay": "play.google.com", "appstore": "itunes.apple.com",
         "search:googleplay": "play.google.com", "search:appstore": "itunes.apple.com",
         "reddit": "oauth.reddit.com", "stackexchange": "api.stackexchange.com", "web": "the web search"}
LABELS = {"en": {"hackernews": "Hacker News", "googleplay": "Google Play", "appstore": "App Store",
                 "search:googleplay": "Google Play app search", "search:appstore": "App Store app search",
                 "reddit": "Reddit", "stackexchange": "Stack Exchange", "web": "Web search"},
          "zh": {"hackernews": "Hacker News", "googleplay": "Google Play", "appstore": "App Store",
                 "search:googleplay": "Google Play 应用搜索", "search:appstore": "App Store 应用搜索",
                 "reddit": "Reddit", "stackexchange": "Stack Exchange", "web": "网页搜索"}}
NO_KEY = {"en": "Reddit: skipped, no API key. A free key: create a \"script\" app at reddit.com/prefs/apps, "
                "then set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET.",
          "zh": "Reddit：未配置 API key，已跳过。免费申请：在 reddit.com/prefs/apps 创建 script 类型应用，"
                "再设置 REDDIT_CLIENT_ID 和 REDDIT_CLIENT_SECRET。"}
SUBREDDIT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_]{1,20}$")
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


def _clean_subs(names: list[str], n: int = 5) -> list[str]:
    out = []
    for x in names:
        x = re.sub(r"^/?r/", "", str(x).strip())
        if SUBREDDIT_RE.match(x) and x.lower() not in {o.lower() for o in out}:
            out.append(x)
    return out[:n]


def plan_search(llm: LLM, idea: dict, used: list[str], round_no: int) -> dict:
    """LLM: where to search only. Code validates every choice and removes used terms, so a
    repeat or an invented site cannot sneak in."""
    user = (f"IDEA\nTarget customer: {idea.get('target_customer') or 'unknown'}\n"
            f"Problem: {idea.get('problem') or 'unknown'}\nSolution: {idea.get('solution') or 'unknown'}\n"
            f"\nSTACK EXCHANGE SITES: {', '.join(web.SE_SITES)}\n")
    if used:
        user += f"\nROUND {round_no} (expansion). PREVIOUSLY USED terms:\n" + "\n".join(f"- {u}" for u in used)
    plan = llm.json(SearchPlan, M2_SEARCH_PLAN_SYSTEM, user, purpose="m2_search_plan")
    seen = {u.lower() for u in used}
    idea_type = plan.idea_type.strip().lower()
    return {"domain": plan.domain.strip()[:200],
            "idea_type": idea_type if idea_type in IDEA_TYPES else "app",
            "hn_queries": _clean_terms(plan.hn_queries, seen, 5),
            "app_search_terms": _clean_terms(plan.app_search_terms, seen, 4),
            "app_category": plan.app_category.strip()[:40],
            "subreddits": _clean_subs(plan.subreddits),
            "stackexchange_sites": [x for x in dict.fromkeys(str(v).strip().lower() for v in plan.stackexchange_sites)
                                    if x in web.SE_SITES][:3],
            "web_queries": _clean_terms(plan.web_queries, seen, 4)}


def search_terms(q: dict) -> list[str]:
    """Every term of one round, for the progress view."""
    return (q.get("hn_queries", []) + q.get("app_search_terms", []) + q.get("web_queries", [])
            + [f"r/{x}" for x in q.get("subreddits", [])] + [f"{x}.stackexchange" for x in q.get("stackexchange_sites", [])])


REUSED = {"en": "Reused the posts collected at {at} for the same search (within {h:g} h); nothing was fetched again.",
          "zh": "{at} 已用相同搜索采集过（{h:g} 小时内），直接复用当时的结果，没有重新抓取。"}


def _fresh(db: Database, key: str, s: Settings) -> dict | None:
    """A saved result for this exact search, if it is recent and its posts are still stored."""
    if s.autocollect_reuse_hours <= 0:
        return None
    saved = db.get_json("meta", "key", key)
    if not saved:
        return None
    age = datetime.now(timezone.utc) - datetime.fromisoformat(saved["at"])
    return saved if age <= timedelta(hours=s.autocollect_reuse_hours) else None


def _cache_key(kind: str, payload) -> str:
    return f"reuse:{kind}:" + sha256_tag(json.dumps(payload, sort_keys=True, ensure_ascii=False))[7:31]


def find_apps(terms: list[str], category: str, per_store: int, exclude: set[str],
              db: Database | None = None, s: Settings | None = None) -> tuple[dict, dict]:
    """Store search (code): {"googleplay": [{app_id, name, url, term}], "appstore": [...]}.
    The category is searched as one more term. Returns (apps, {store: first error}).
    With db and s, a search for the same terms within the reuse window returns the saved apps."""
    key = _cache_key("apps", {"terms": terms, "category": category, "per_store": per_store,
                              "exclude": sorted(exclude)})
    if db is not None and s is not None and (saved := _fresh(db, key, s)):
        exclude.update(a["app_id"] for v in saved["apps"].values() for a in v)
        return saved["apps"], {}
    apps, errors = _find_apps(terms, category, per_store, exclude)
    if db is not None and any(apps.values()):
        db.put_json("meta", "key", key, {"at": datetime.now(timezone.utc).isoformat(), "apps": apps})
    return apps, errors


def _find_apps(terms: list[str], category: str, per_store: int, exclude: set[str]) -> tuple[dict, dict]:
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


def fetch_round(db: Database, s: Settings, plan: dict, mix: tuple[str, ...], apps: dict, seen_urls: set[str],
                lang: str, tick: Callable[[str], None] | None = None,
                on_source: Callable[[str, dict], None] | None = None) -> dict:
    """Runs the collectors of one search plan (code only) and saves the posts.
    Returns {"sources": {name: {ids, new, errors}}, "messages": [...], "pages": [...]}.
    Used by auto-collect rounds and by the probe step (m2_probe)."""
    reddit_ok = bool(s.reddit_client_id and s.reddit_client_secret)
    hn = plan.get("hn_queries") or []
    pages: list[dict] = []
    out = {"sources": {}, "messages": [], "pages": pages, "reused_at": None}
    key = _cache_key("fetch", {
        "mix": sorted(mix), "reddit": reddit_ok, "apps": {k: sorted(a["app_id"] for a in v) for k, v in apps.items()},
        **{k: plan.get(k) or [] for k in ("hn_queries", "subreddits", "stackexchange_sites", "web_queries")},
        "limits": [s.autocollect_hn_per_query, s.autocollect_reviews_per_star, s.autocollect_apple_pages,
                   s.autocollect_reddit_per_query, s.autocollect_se_per_query, s.autocollect_web_pages]})
    saved = _fresh(db, key, s)
    if saved:
        stored = {r["item_id"] for r in db.query("SELECT item_id FROM raw_posts")}
        if all(set(v["ids"]) <= stored for v in saved["sources"].values()):
            for source, v in saved["sources"].items():
                out["sources"][source] = {"ids": set(v["ids"]), "new": 0, "errors": 0}
                if on_source:
                    on_source(source, out["sources"][source])
            pages.extend(saved.get("pages") or [])
            seen_urls.update(pg["url"] for pg in pages)
            out["reused_at"] = saved["at"]
            return out

    def run_web():
        posts, got = web.collect_web(s, plan.get("web_queries") or [], s.autocollect_web_results,
                                     s.autocollect_web_pages, seen_urls, s.autocollect_web_delay)
        pages.extend(got)
        return posts

    gp, ap = apps.get("googleplay") or [], apps.get("appstore") or []
    jobs = [("hackernews", ", ".join(hn), lambda: col.collect_hn(s, hn, s.autocollect_hn_per_query)),
            ("googleplay", ", ".join(a["app_id"] for a in gp),
             lambda: col.collect_play(s, [a["app_id"] for a in gp], s.autocollect_reviews_per_star)),
            ("appstore", ", ".join(a["app_id"] for a in ap),
             lambda: col.collect_apple(s, [a["app_id"] for a in ap], pages=s.autocollect_apple_pages)),
            ("reddit", ", ".join(f"r/{x}" for x in plan.get("subreddits") or []) if reddit_ok and hn else "",
             lambda: col.collect_reddit(s, hn[:3], plan["subreddits"], s.autocollect_reddit_per_query)),
            ("stackexchange", ", ".join(plan.get("stackexchange_sites") or []) if hn else "",
             lambda: web.collect_stackexchange(s, hn[:3], plan["stackexchange_sites"], s.autocollect_se_per_query)),
            ("web", ", ".join(plan.get("web_queries") or []), run_web)]
    for source, target_desc, fn in jobs:
        if source not in mix or not target_desc:
            continue
        if tick:
            tick(f"fetch:{source}")
        before = len(col.FAILURES)
        try:
            posts = fn()
        except Exception as e:  # noqa: BLE001  (a collector that raises instead of recording)
            col._fail(source, target_desc, e)
            posts = []
        errs = col.FAILURES[before:]
        new = col.save_posts(db, posts)
        out["sources"][source] = {"ids": {p.item_id for p in posts}, "new": new, "errors": len(errs)}
        if errs and not posts:      # the whole source failed: say why
            out["messages"].append(explain(source, errs[0]["error"], lang))
        _record(db, source, target_desc, len(posts), errs)
        if on_source:
            on_source(source, out["sources"][source])
        if tick:
            tick(f"fetched:{source}")
    if any(v["ids"] for v in out["sources"].values()):      # failures are not cached: they are retried
        db.put_json("meta", "key", key, {"at": datetime.now(timezone.utc).isoformat(), "pages": pages,
                                         "sources": {k: {"ids": sorted(v["ids"])} for k, v in out["sources"].items()}})
    return out


def auto_collect(llm: LLM, db: Database, s: Settings, idea: dict, reason: str = "",
                 progress: Callable[[dict], None] | None = None) -> dict:
    """Fetches posts for the idea; returns what was searched, per-source counts, plain-language
    errors and the coverage status. Writes meta 'evidence_coverage' for the report."""
    lang = detect_lang(str(idea.get("problem") or idea.get("solution") or ""))   # messages follow the idea
    target = s.autocollect_min_posts
    state = {"reason": reason, "status": "running", "round": 0, "max_rounds": s.autocollect_max_rounds,
             "target": target, "found": 0, "new_posts": 0, "domain": "", "category": "", "idea_type": "",
             "search_provider": web.search_provider(s), "sources": {}, "skipped": {},
             "queries": [], "apps": [], "pages": [], "messages": [], "lang": lang}
    found: set[str] = set()
    used: list[str] = []
    seen_apps: set[str] = set()
    seen_urls: set[str] = set()

    def tick(step: str) -> None:
        state["step"] = step
        if progress:
            progress(dict(state))

    def src(name: str) -> dict:
        return state["sources"].setdefault(name, {"found": 0, "new": 0, "errors": 0})

    for rnd in range(1, s.autocollect_max_rounds + 1):
        state["round"] = rnd
        tick("plan")
        plan = plan_search(llm, idea, used, rnd)
        if not state["idea_type"]:            # round 1 fixes the type and so the source mix
            state["idea_type"] = plan["idea_type"]
        mix = SOURCE_MIX[state["idea_type"]]
        reddit_ok = bool(s.reddit_client_id and s.reddit_client_secret)
        for name in mix:                       # show every planned source, even before it returns
            if name != "reddit" or reddit_ok:
                src(name)
        state["domain"] = state["domain"] or plan["domain"]
        state["category"] = state["category"] or plan["app_category"]
        used += plan["hn_queries"] + plan["app_search_terms"] + plan["web_queries"]
        state["queries"].append({"round": rnd, **plan})

        apps = {"googleplay": [], "appstore": []}
        if "googleplay" in mix or "appstore" in mix:
            tick("find_apps")
            apps, search_errs = find_apps(plan["app_search_terms"], plan["app_category"] if rnd == 1 else "",
                                          s.autocollect_apps_per_store, seen_apps, db, s)
            for store, err in search_errs.items():
                if not apps[store]:          # this store's search failed and found nothing
                    src(store)["errors"] += 1
                    state["messages"].append(explain(f"search:{store}", err, lang))
            state["apps"] += [{"store": k, "round": rnd, **a} for k, v in apps.items() for a in v]

        if "reddit" in mix and plan["subreddits"] and not reddit_ok and "reddit" not in state["skipped"]:
            state["skipped"]["reddit"] = NO_KEY[lang]

        def add(source: str, st: dict) -> None:      # live counts for the progress view
            ids = st["ids"] - found
            found.update(ids)
            agg = src(source)
            agg["found"] += len(ids)
            agg["new"] += st["new"]
            agg["errors"] += st["errors"]
            state["new_posts"] += st["new"]
            state["found"] = len(found)

        got = fetch_round(db, s, plan, mix, apps, seen_urls, lang, tick, add)
        if got["reused_at"]:
            state["reused_at"] = state.get("reused_at") or got["reused_at"]
        state["messages"] += got["messages"]
        state["pages"] += [{"round": rnd, **pg} for pg in got["pages"]]
        if len(found) >= target:
            break

    if state.get("reused_at"):
        state["messages"].insert(0, REUSED[lang].format(at=state["reused_at"][:16].replace("T", " ") + " UTC",
                                                        h=s.autocollect_reuse_hours))
    state["messages"] += list(state["skipped"].values())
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
