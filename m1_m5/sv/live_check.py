"""Live check: does every real data source, model and lookup work from THIS machine?

The unit tests are offline (fakes), so they cannot tell whether DuckDuckGo throttles you,
whether Reddit accepts your key or whether SingStat can be read. This command makes one
small real request per source and prints PASS / FAIL / SKIP with the reason:

    uv run python run.py live-check            # sources and models: a few cents at most
    uv run python run.py live-check --full     # + one whole validation of a sample idea in a
                                               #   temporary database (DeepSeek tokens, a few minutes)

The result is also saved to outputs/live_check.json. Exit code 1 when a required check fails
(the main LLM, Hacker News, Google Play, App Store); optional ones (Reddit, Tavily, OpenAI) only warn."""
from __future__ import annotations

import json
import tempfile
import time
from dataclasses import replace
from pathlib import Path

from pydantic import BaseModel

from .config import Settings

REQUIRED = ("main LLM (M1-M5)", "hackernews", "googleplay", "appstore")
IDEA = {"target_customer": "university students sharing a rented flat",
        "problem": "Splitting rent, utilities and groceries between flatmates is tedious and causes arguments",
        "solution": "a web app that tracks shared expenses and settles balances"}
PROFILE = {"interests": ["personal finance"], "skills": ["Python", "web apps"], "budget_sgd": 800,
           "hours_per_week": 12, "network": ["university hall residents"], "location": "Singapore"}


class Ping(BaseModel):
    ok: bool
    word: str


def _run(name: str, fn) -> dict:
    from . import m2_collect as col
    t, seen = time.time(), len(col.FAILURES)
    try:
        status, detail = fn()
    except Exception as e:  # noqa: BLE001
        status, detail = "FAIL", f"{type(e).__name__}: {str(e)[:200]}"
    if status == "FAIL" and len(col.FAILURES) > seen:          # say WHY a source returned nothing
        detail += " | reason: " + "; ".join(f["error"][:160] for f in col.FAILURES[seen:][:2])
    return {"check": name, "status": status, "detail": detail, "seconds": round(time.time() - t, 1)}


def _count(posts, what: str) -> tuple[str, str]:
    n = len(posts)
    return ("PASS", f"{n} {what}") if n else ("FAIL", f"0 {what} (blocked, rate-limited or nothing found)")


def checks(s: Settings) -> list[tuple[str, callable]]:
    from . import m2_collect as col
    from . import m2_web as web
    from .db import Database
    from .llm import LLM

    def deepseek():
        if not s.deepseek_api_key:
            return "FAIL", "DEEPSEEK_API_KEY is not set in m1_m5/.env (it also holds an OpenAI key when DEEPSEEK_BASE_URL points to OpenAI)"
        llm = LLM(s, Database(":memory:"))
        out = llm.json(Ping, "Answer with ok=true and one English word.", f"ping {time.time()}", purpose="live_check")
        host = s.deepseek_base_url.split("//")[-1].split("/")[0]
        return ("PASS", f"{s.model_main} at {host} answered ({out.word})") if out.ok else ("FAIL", "unexpected answer")

    def openai_m11():
        from sv11.config import Settings as M11
        m = M11.from_env()
        if not m.openai_api_key:
            return "SKIP", "OPENAI_API_KEY not set: M11 advice shows 'unavailable', everything else works"
        from openai import OpenAI
        r = OpenAI(api_key=m.openai_api_key, timeout=60).chat.completions.create(
            model=m.model, messages=[{"role": "user", "content": "Reply with the word ok."}], max_tokens=5)
        return "PASS", f"{m.model}: {r.choices[0].message.content!r}"

    def reddit():
        mode = col.reddit_mode(s)
        if not mode:
            return "SKIP", "no REDDIT_CLIENT_ID / SECRET and SV_REDDIT_ARCHIVE=0"
        posts = col.collect_reddit(s, ["split rent"], ["roommates"], per_query=5)
        st, msg = _count(posts, "posts and comments" if mode == "archive" else "posts")
        return st, (f"via Arctic Shift archive (no key): {msg}" if mode == "archive" else msg)

    def web_search():
        hits = web.search_web(s, "splitwise alternative roommates forum", 5)
        engine = "Tavily" if s.tavily_api_key else "DuckDuckGo (no TAVILY_API_KEY)"
        return ("PASS", f"{len(hits)} results via {engine}") if hits else ("FAIL", f"no results via {engine}")

    def web_pages():
        hits = web.search_web(s, "splitting bills with roommates forum", 6)
        kinds = []
        for h in hits[:4]:
            kind, posts = web.page_posts(s, h["url"], delay=1.0)
            kinds.append(f"{kind}:{len(posts)}")
            if posts:
                return "PASS", f"read {h['url'][:70]} ({kind}, {len(posts)} posts); tried {', '.join(kinds)}"
        return "FAIL", "no readable page among the results: " + (", ".join(kinds) or "no results")

    def competitors():
        from .m5_competitors import store_search
        return _count(store_search("bill splitting", 2), "app-store candidates")

    def world_bank():
        from m6_m7.sources import world_bank as wb
        f = wb(lambda u: web.fetch_html(u, delay=0), "SP.POP.TOTL", "Singapore")
        return ("PASS", f"Singapore population {f['value']:,.0f} ({f.get('year')})") if f else ("FAIL", "no answer")

    def singstat():
        txt = web.fetch_html("https://www.singstat.gov.sg/find-data/search-by-theme/households/households/latest-data",
                             delay=0)
        return ("PASS", f"page read ({len(txt):,} characters)") if txt else ("FAIL", "not readable (blocked or robots.txt)")

    return [
        ("main LLM (M1-M5)", deepseek),
        ("openai (M11)", openai_m11),
        ("hackernews", lambda: _count(col.collect_hn(s, ["split bills roommates"], per_query=5), "posts")),
        ("googleplay", lambda: _count(col.collect_play(s, ["com.Splitwise.SplitwiseMobile"], per_score=5,
                                                       scores=(1,)), "reviews")),
        ("appstore", lambda: _count(col.collect_apple(s, ["458023433"], pages=1), "reviews")),
        ("reddit", reddit),
        ("stackexchange", lambda: _count(web.collect_stackexchange(s, ["split expenses roommates"], ["money"],
                                                                   per_query=5), "questions")),
        ("web search", web_search),
        ("web pages (forums, reviews)", web_pages),
        ("M5 app-store search", competitors),
        ("M6 World Bank API", world_bank),
        ("M6 SingStat page", singstat),
    ]


def full_run(s: Settings) -> dict:
    """One whole validation of a sample idea, in a temporary database (your data is untouched)."""
    from . import pipeline
    from .db import Database
    from .embed import Embedder
    from .llm import LLM
    with tempfile.TemporaryDirectory() as tmp:
        st = replace(s, db_path=str(Path(tmp) / "live.db"))
        db = Database(st.db_path)
        llm, emb = LLM(st, db), Embedder(st, db)
        pipeline.save_profile_dict(db, emb, PROFILE, ["(live check sample profile)"], 1)
        pipeline.set_idea(db, None, note="live check", **IDEA)
        last = {"step": None, "t": time.time()}
        names = {"collect": "collecting posts from the web", "extract": "reading each post (screen + quote check)",
                 "cluster": "grouping pains", "score": "scoring evidence", "idea_check": "checking the idea",
                 "probe": "follow-up questions: targeted search", "probe_answer": "answering follow-up questions",
                 "match": "founder fit", "compete": "competitor scan", "report": "writing the report"}

        def show(info: dict) -> None:            # one line per stage instead of one per HTTP request
            cur = info.get("current")
            if cur and cur != last["step"]:
                print(f"  [{time.time() - last['t']:6.0f}s] {names.get(cur, cur)} ...", flush=True)
                last["step"] = cur
        res = pipeline.validate(llm, emb, db, st, auto_collect=True, report_path=str(Path(tmp) / "report.md"),
                                progress=show)
        rep = pipeline.report_json(db) if res["ok"] else {}
        cov = rep.get("evidence_coverage") or {}
        ic = rep.get("idea_check") or {}
        tokens = db.query("SELECT COALESCE(SUM(prompt_tokens + completion_tokens), 0) n FROM llm_usage")[0]["n"]
        out = {"ok": res["ok"], "stages": [(x["stage"], "ok" if x["ok"] else f"failed: {x.get('error')}")
                                           for x in res["stages"]],
               "posts_collected": cov.get("found"), "coverage": cov.get("status"),
               "sources": {k: v.get("found") for k, v in (cov.get("sources") or {}).items()},
               "idea_check": ic.get("verdict"), "authors_stating_problem": ic.get("matched_authors"),
               "top_pains": [p.get("fit", {}).get("canonical_pain") for p in (rep.get("pains") or [])[:3]],
               "product_complaints": [c.get("canonical_pain") for c in (rep.get("product_complaints") or [])[:3]],
               "probes": [(q.get("question"), q.get("status")) for q in (rep.get("probes") or {}).get("questions", [])],
               "tokens": tokens}
        if res["ok"]:
            try:
                import m6_m7
                m7 = m6_m7.business_model(llm, rep)
                out["m7"] = {"recommended": m7.get("recommended"),
                             "checks": [(c["check"], c["status"]) for c in m7.get("checks", [])]}
            except Exception as e:  # noqa: BLE001
                out["m7"] = f"failed: {e}"
        return out


def main(s: Settings, full: bool = False, out_path: str = "outputs/live_check.json") -> int:
    rows = []
    for name, fn in checks(s):
        r = _run(name, fn)
        rows.append(r)
        print(f"{r['status']:<5} {name:<28} {r['seconds']:>5}s  {r['detail']}", flush=True)
    result = {"checks": rows}
    if full:
        print("\nFull validation of a sample idea (temporary database, uses DeepSeek tokens)...", flush=True)
        t = time.time()
        try:
            result["full"] = full_run(s)
        except Exception as e:  # noqa: BLE001
            result["full"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
        result["full"]["seconds"] = round(time.time() - t)
        print(json.dumps(result["full"], indent=2, ensure_ascii=False))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    failed = [r["check"] for r in rows if r["status"] == "FAIL" and r["check"] in REQUIRED]
    warn = [r["check"] for r in rows if r["status"] == "FAIL" and r["check"] not in REQUIRED]
    print(f"\nSaved to {out_path}. Required failing: {failed or 'none'}; optional failing: {warn or 'none'}.")
    if full and not result["full"].get("ok"):
        failed.append("full validation")
    return 1 if failed else 0
