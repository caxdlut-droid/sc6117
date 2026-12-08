"""End-to-end evaluation: every idea of an evaluation set through the whole system and
through a plain-LLM baseline, with the numbers Evaluation.pdf needs.

    uv run python run.py eval                          # all ideas in eval/ideas.json
    uv run python run.py eval --only flaky_ci pet_sitter
    uv run python run.py eval --summary-only           # rebuild tables (e.g. after labelling)

Each idea gets its own database under outputs/eval/<run>/<idea_id>/ (your data is untouched).
A finished idea is skipped when the run is started again, so an interrupted run resumes.

System  = M1 profile + idea -> validate(auto_collect) -> report -> M11 advice (-> M7 pricing).
Baseline = one call to the same model with no tools: "list the pains with a real quote and
           link, the competitors with price and link, and a verdict" - what a founder gets
           from a chatbot. Its quotes, links and prices are checked against the live pages
           with the same quote rule the system uses (textutil.quote_ok).

Written per run:
  summary.csv / summary.md  one row per idea, system vs baseline
  failures.md               failure cases found from the numbers (draft for the analysis)
  labels.csv                blinded pains of A and B for human relevance labels (key in labels_key.json)
"""
from __future__ import annotations

import csv
import json
import os
import random
import re
import time
from dataclasses import replace
from pathlib import Path
from typing import Literal

from .config import Settings
from .schemas import Str, Strict
from .textutil import quote_ok

PLATFORM_DYNAMIC = ("play.google.com", "apps.apple.com")   # review text is rendered by script


# ----------------------------------------------------------------------------- baseline
class BPain(Strict):
    pain: Str(300)
    quote: Str(400)
    source_url: Str(400)


class BCompetitor(Strict):
    name: Str(120)
    price: Str(120)
    url: Str(400)


class BaselineOut(Strict):
    pains: list[BPain]
    competitors: list[BCompetitor]
    verdict: Literal["proceed", "pivot", "drop"]
    confidence: Literal["low", "medium", "high"]
    reasons: list[Str(300)]


BASELINE_SYSTEM = (
    "You are a startup analyst. Validate the founder's idea. List the 5 most important customer pain "
    "points for it; for each give a verbatim quote from a real public post (forum, review, Q&A) and the "
    "URL of that post. List up to 5 existing competitors with their price and website URL. Then give a "
    "verdict: proceed, pivot or drop, a confidence and up to 5 reasons. Consider the founder's profile.")


def baseline_user(idea: dict, profile: dict) -> str:
    return (f"Target customer: {idea['target_customer']}\nProblem: {idea['problem']}\n"
            f"Solution: {idea['solution']}\nFounder profile: {json.dumps(profile, ensure_ascii=False)}")


REDDIT_LINK = re.compile(r"reddit\.com/r/([^/?#]+)/comments/([a-z0-9]+)(?:/[^/?#]*/([a-z0-9]+))?", re.I)


def _reddit_lookup(url: str) -> tuple[str, str] | None:
    """Reddit forbids robots on reddit.com, so a reddit link is looked up by its id in the public
    Arctic Shift archive instead. (status, text): ok with the post or comment text; not_found when
    no such id exists; wrong_post when the id belongs to another subreddit (the link was made up);
    unreachable when the archive does not answer. None for links that are not reddit posts."""
    m = REDDIT_LINK.search(url)
    if not m:
        return None
    import requests
    sub, post_id, comment_id = m.group(1).lower(), m.group(2), m.group(3)
    kind, rid = ("comments", comment_id) if comment_id else ("posts", post_id)
    base = Settings().reddit_archive_url.rstrip("/")
    for attempt in range(2):
        time.sleep(0.5 + 4 * attempt)
        try:
            r = requests.get(f"{base}/api/{kind}/ids", params={"ids": rid}, timeout=40)
            body = r.json()
        except (requests.RequestException, ValueError):
            continue
        if r.status_code == 200 and not body.get("error"):
            rows = body.get("data") or []
            if not rows:
                return "not_found", ""
            row = rows[0]
            if str(row.get("subreddit", "")).lower() != sub:
                return "wrong_post", ""
            text = row.get("body") if comment_id else f"{row.get('title') or ''}\n{row.get('selftext') or ''}"
            return "ok", text or ""
    return "unreachable", ""


HN_LINK = re.compile(r"news\.ycombinator\.com/item\?id=(\d+)", re.I)
HN_ITEM = "https://hacker-news.firebaseio.com/v0/item/{}.json"


def _hn_lookup(url: str) -> tuple[str, str] | None:
    """Hacker News throttles page fetches in a burst, so an HN link is read through the official
    item API by its id (the same text M2 collected through Algolia). (status, text): ok, not_found
    (no such item, or deleted), unreachable. None for links that are not HN items."""
    m = HN_LINK.search(url)
    if not m:
        return None
    import requests
    from .m2_collect import _html_to_text
    for attempt in range(2):
        time.sleep(0.3 + 3 * attempt)
        try:
            r = requests.get(HN_ITEM.format(m.group(1)), timeout=20)
            item = r.json()
        except (requests.RequestException, ValueError):
            continue
        if r.status_code != 200:
            continue
        if not item or item.get("deleted") or item.get("dead"):
            return "not_found", ""
        return "ok", _html_to_text(f"{item.get('title') or ''}\n{item.get('text') or ''}")
    return "unreachable", ""


def _fetch(url: str) -> tuple[str, str]:
    """(status, full visible text). status: ok | robots_blocked | not_found | wrong_post | unreachable.
    Reddit links are looked up in the Arctic Shift archive by id (_reddit_lookup), Hacker News
    links in the official HN item API (_hn_lookup).
    The whole page is read (no length cut), Discourse topics through their JSON (what M2 read),
    and a refused or failed request is tried once more after a pause (Stack Exchange throttles)."""
    import requests
    from bs4 import BeautifulSoup
    from .m2_web import UA, _discourse_json_url
    from .m5_competitors import robots_allowed
    found = _reddit_lookup(url)
    if found is None:
        found = _hn_lookup(url)
    if found is not None:
        return found
    if not robots_allowed(url):
        return "robots_blocked", ""
    target = _discourse_json_url(url) or url
    r = None
    for attempt in range(2):
        time.sleep(0.5 + 3 * attempt)
        try:
            r = requests.get(target, headers={"User-Agent": UA}, timeout=20)
        except requests.RequestException:
            r = None
            continue
        if r.status_code not in (429, 500, 502, 503, 504):
            break
    if r is None:
        return "unreachable", ""
    if r.status_code in (404, 410):
        return "not_found", ""
    if r.status_code != 200:
        return "unreachable", ""
    if target != url:
        try:
            posts = (r.json().get("post_stream") or {}).get("posts", [])
            html = r.json().get("title", "") + " " + " ".join(p.get("cooked", "") for p in posts)
        except ValueError:
            return "unreachable", ""
    elif "html" in r.headers.get("content-type", ""):
        html = r.text
    else:
        return "unreachable", ""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return "ok", soup.get_text(" ", strip=True)


CHECKS = ("verified", "quote_not_found", "price_not_found", "wrong_post", "robots_blocked", "not_found", "unreachable",
          "not_checkable", "no_url")


def check_link(url: str, quote: str = "", price: str = "", fetch=None) -> str:
    """verified | quote_not_found | price_not_found | wrong_post (reddit id of another subreddit) |
    robots_blocked | not_found (404/410, or a reddit id the archive does not have) |
    unreachable | not_checkable (app-store review pages, rendered by script) | no_url.
    fetch(url) -> (status, text); status "ok" means the text is the page."""
    fetch = fetch or _fetch
    if not url.startswith("http"):
        return "no_url"
    if any(d in url for d in PLATFORM_DYNAMIC):
        return "not_checkable"
    status, text = fetch(url)
    if status != "ok":
        return status
    if quote:
        return "verified" if quote_ok(text, quote) else "quote_not_found"
    if price:
        nums = re.findall(r"\d+(?:[.,]\d+)?", price)
        if not nums:
            return "verified" if "free" in price.lower() and "free" in text.lower() else "price_not_found"
        return "verified" if any(n in text for n in nums) else "price_not_found"
    return "verified"


def recheck_baseline(b: dict, fetch=None) -> dict:
    for p in b.get("pains", []):
        p["check"] = check_link(p["source_url"], quote=p["quote"], fetch=fetch)
    for c in b.get("competitors", []):
        c["check"] = check_link(c["url"], price=c["price"], fetch=fetch)
    return b


def run_baseline(llm, idea: dict, profile: dict, fetch=None) -> dict:
    t0 = time.time()
    before = _tokens(llm.db)
    out = llm.json(BaselineOut, BASELINE_SYSTEM, baseline_user(idea, profile), purpose="eval_baseline").model_dump()
    seconds = time.time() - t0
    recheck_baseline(out, fetch)
    after = _tokens(llm.db)
    out["seconds"] = round(seconds, 1)
    out["tokens"] = {"prompt": after[0] - before[0], "completion": after[1] - before[1]}
    return out


# ----------------------------------------------------------------------------- system
def _tokens(db) -> tuple[int, int]:
    r = db.query("SELECT COALESCE(SUM(prompt_tokens),0) p, COALESCE(SUM(completion_tokens),0) c FROM llm_usage")[0]
    return int(r["p"]), int(r["c"])


def _evidence_rows(rep: dict, top: int = 3, per: int = 3) -> list[dict]:
    rows = []
    for p in (rep.get("pains") or [])[:top]:
        for e in ((p.get("score") or {}).get("evidence") or [])[:per]:
            rows.append({"pain": (p.get("fit") or {}).get("canonical_pain", ""), "quote": e.get("quote", ""),
                         "source_url": e.get("source_url") or e.get("url") or "", "platform": e.get("platform", "")})
    return rows


def run_system(s: Settings, idea: dict, profile: dict, folder: Path, progress=None) -> dict:
    from . import pipeline
    from .db import Database
    from .embed import Embedder
    from .llm import LLM
    st = replace(s, db_path=str(folder / "sv.db"))
    db = Database(st.db_path)
    llm, emb = LLM(st, db), Embedder(st, db)
    pipeline.save_profile_dict(db, emb, profile, ["(evaluation profile)"], 1)
    pipeline.set_idea(db, None, note=f"eval {idea['id']}",
                      **{k: idea[k] for k in ("target_customer", "problem", "solution")})
    t0, last = time.time(), [None]

    def show(info: dict) -> None:                 # one line per stage
        cur = info.get("current")
        if cur and cur != last[0]:
            print(f"    [{time.time() - t0:5.0f}s] {cur}", flush=True)
            last[0] = cur
    progress = progress or show
    res = pipeline.validate(llm, emb, db, st, auto_collect=True, report_path=str(folder / "report.md"),
                            progress=progress)
    seconds = time.time() - t0
    rep = pipeline.report_json(db) if res["ok"] else {}
    out = {"ok": res["ok"], "seconds": round(seconds, 1),
           "stages": [{"stage": x["stage"], "ok": x["ok"], "seconds": x.get("seconds"),
                       **({"error": x["error"]} if x.get("error") else {})} for x in res["stages"]],
           "tokens": dict(zip(("prompt", "completion"), _tokens(db)))}
    (folder / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if res["ok"]:
        out["m11"] = _m11(rep, idea["id"])
        out["m7"] = _m7(llm, rep)
    return out


def _m11(rep: dict, report_id: str) -> dict:
    try:
        from sv11.advice import advise
        from sv11.config import Settings as M11Settings
        from sv11.db import Database as M11Db
        from sv11.llm import LLM as M11LLM
        ms = M11Settings.from_env()
        Path(ms.db_path).parent.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        a = advise(M11LLM(ms, M11Db(ms.db_path)), ms, rep, report_id)
        return {"verdict": a["verdict"], "confidence": a["confidence"], "agreement": a["agreement"],
                "reasons": a["reasons"][:3], "gate_notes": a.get("gate_notes"),
                "seconds": round(time.time() - t0, 1), "model": ms.model,
                "converter": a["meta"].get("converter_version"), "prompt": a["meta"].get("prompt_version"),
                "tokens": {"prompt": a["meta"]["prompt_tokens"], "completion": a["meta"]["completion_tokens"]}}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:300]}


def _m7(llm, rep: dict) -> dict:
    try:
        import m6_m7
        m7 = m6_m7.business_model(llm, rep)
        return {"recommended": m7.get("recommended"),
                "checks": [(c["check"], c["status"]) for c in m7.get("checks", [])]}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:300]}


# ----------------------------------------------------------------------------- metrics
def usd(tokens: dict) -> float:
    pin = float(os.getenv("EVAL_USD_PER_M_IN", "0.40"))     # gpt-4.1-mini list price per 1M tokens
    pout = float(os.getenv("EVAL_USD_PER_M_OUT", "1.60"))
    return round((tokens.get("prompt", 0) * pin + tokens.get("completion", 0) * pout) / 1e6, 4)


def _share(checks: list[str]) -> tuple[float | None, int]:
    """Verified share among checkable links (not_checkable excluded), and that denominator."""
    den = [c for c in checks if c != "not_checkable"]
    return (round(sum(c == "verified" for c in den) / len(den), 3) if den else None), len(den)


def _counts(checks: list[str]) -> str:
    """'verified:5 robots_blocked:1' (CSV-friendly; parsed back by _parse_counts)."""
    return " ".join(f"{k}:{checks.count(k)}" for k in CHECKS if k in checks)


def _parse_counts(s: str) -> dict[str, int]:
    return {k: int(v) for k, v in (x.split(":") for x in (s or "").split())}


def pooled(rows: list[dict], col: str) -> dict:
    """Status counts over all ideas, the verified share among checkable links (app-store review
    pages excluded) and among pages that could actually be read (robots / 404 / errors excluded)."""
    tot: dict[str, int] = {}
    for r in rows:
        for k, v in _parse_counts(r.get(col, "")).items():
            tot[k] = tot.get(k, 0) + v
    ver = tot.get("verified", 0)
    checkable = sum(v for k, v in tot.items() if k not in ("not_checkable", "no_url"))
    read = ver + tot.get("quote_not_found", 0) + tot.get("price_not_found", 0) + tot.get("wrong_post", 0)
    return {"counts": tot, "verified": ver, "checkable": checkable, "read": read,
            "share_checkable": round(ver / checkable, 3) if checkable else None,
            "share_read": round(ver / read, 3) if read else None}


def metrics(idea: dict, sysr: dict, rep: dict, base: dict, live: list[dict]) -> dict:
    tr = rep.get("traceability") or {}
    cov = rep.get("evidence_coverage") or {}
    ic = rep.get("idea_check") or {}
    pains = rep.get("pains") or []
    comps = [c for p in pains for c in (p.get("competitors") or [])]
    priced = [c for c in comps if c.get("price") and c["price"] != "not published"]
    m11 = sysr.get("m11") or {}
    sys_tok = {k: (sysr.get("tokens") or {}).get(k, 0) + (m11.get("tokens") or {}).get(k, 0)
               for k in ("prompt", "completion")}
    q_share, q_n = _share([r["check"] for r in live])
    bq_share, bq_n = _share([p["check"] for p in base.get("pains", [])])
    bp_share, bp_n = _share([c["check"] for c in base.get("competitors", [])])
    top = pains[0] if pains else {}
    return {
        "id": idea["id"], "type": idea.get("type", ""), "ok": sysr.get("ok"),
        "minutes": round((sysr.get("seconds") or 0) / 60, 1),
        "raw_posts": tr.get("raw_posts"), "pain_claims": tr.get("pain_claims"),
        "unsupported_quotes_dropped": tr.get("unsupported_quotes"),
        "sources_with_posts": sum(1 for v in (cov.get("sources") or {}).values() if v.get("found")),
        "idea_check": ic.get("verdict"), "authors_stating_problem": ic.get("matched_authors"),
        "pains_reported": len(pains), "top_pain": (top.get("fit") or {}).get("canonical_pain", ""),
        "top_pain_authors": (top.get("score") or {}).get("n_authors"),
        "top_pain_platforms": (top.get("score") or {}).get("n_platforms"),
        "product_complaints": len(rep.get("product_complaints") or []),
        "m4_citation_resets": tr.get("m4_citation_resets"),
        "competitors": len(comps), "prices_quoted_verbatim": sum(bool(c.get("pricing_quote")) for c in priced),
        "prices_shown": len(priced),
        "live_quote_verified": q_share, "live_quote_checked": q_n,
        "live_quote_status": _counts([r["check"] for r in live]),
        "m11_verdict": m11.get("verdict"), "m11_confidence": m11.get("confidence"),
        "m11_agreement": _agree(m11.get("agreement")), "acceptable": "/".join(idea.get("acceptable", [])),
        "m11_in_acceptable": (m11.get("verdict") in idea.get("acceptable", [])) if m11.get("verdict") else None,
        "m7_recommended": (sysr.get("m7") or {}).get("recommended"),
        "system_tokens": sys_tok["prompt"] + sys_tok["completion"], "system_usd": usd(sys_tok),
        "base_verdict": base.get("verdict"),
        "base_in_acceptable": base.get("verdict") in idea.get("acceptable", []) if base else None,
        "base_quote_verified": bq_share, "base_quote_checked": bq_n,
        "base_price_verified": bp_share, "base_price_checked": bp_n,
        "base_quote_status": _counts([p["check"] for p in base.get("pains", [])]),
        "base_price_status": _counts([c["check"] for c in base.get("competitors", [])]),
        "base_seconds": base.get("seconds"),
        "base_usd": usd(base.get("tokens") or {}),
    }


# ----------------------------------------------------------------------------- failures
def _agree(a) -> float | None:
    """M11 agreement is {runs, majority, votes, has_majority}; share of runs behind the verdict."""
    if isinstance(a, dict):
        return round(a["majority"] / a["runs"], 2) if a.get("runs") else None
    return a if isinstance(a, (int, float)) else None


def _text(r) -> str:
    """M11 reasons are {claim, evidence_ids}; older or other outputs may be plain strings."""
    return r.get("claim", "") if isinstance(r, dict) else str(r)


def failure_cases(idea: dict, sysr: dict, rep: dict, base: dict, live: list[dict], m: dict) -> list[dict]:
    """Failure candidates read off the numbers. Each one names the symptom and the evidence;
    cause and fix are the usual explanation for that symptom and must be checked by a person."""
    out = []

    def add(kind, symptom, evidence, cause, fix):
        out.append({"idea": idea["id"], "kind": kind, "symptom": symptom, "evidence": evidence,
                    "likely_cause": cause, "possible_fix": fix})
    for st in sysr.get("stages", []):
        if not st["ok"]:
            add("stage_failure", f"stage {st['stage']} failed", st.get("error", ""),
                "external service or model error", "retry with backoff; show partial report")
    cov = rep.get("evidence_coverage") or {}
    empty = [k for k, v in (cov.get("sources") or {}).items() if not v.get("found")]
    if empty:
        add("source_coverage", f"{len(empty)} source(s) returned no posts", ", ".join(sorted(empty)),
            "the idea's audience does not post there, the source is rate-limited or needs a key",
            "add audience-specific sources (e.g. Reddit via key, niche forums)")
    if m.get("idea_check") and m["idea_check"] != "supported":
        add("weak_evidence", f"idea check = {m['idea_check']}",
            f"{m.get('authors_stating_problem')} author(s) state the problem; {m.get('raw_posts')} posts collected",
            "the problem is rarely written about publicly (offline / B2B / niche audience)",
            "interviews or surveys as an extra evidence source; say so in the report (already done)")
    if m.get("top_pain_platforms") == 1:
        add("single_platform", "top pain comes from a single platform", m.get("top_pain", ""),
            "one source dominated the sample", "balance the per-source quota")
    if m.get("product_complaints") and not m.get("pains_reported"):
        add("only_product_complaints", "only complaints about existing apps, no customer problem",
            f"{m['product_complaints']} product complaint cluster(s)",
            "collection queries matched app reviews more than problem discussions",
            "query templates that ask about the problem, not the product category")
    if m.get("m4_citation_resets"):
        add("citation_reset", f"M4 reset {m['m4_citation_resets']} fit score(s) for uncited claims",
            m.get("top_pain", ""), "the model paraphrased instead of quoting", "stricter prompt / retry (in place)")
    if m.get("prices_shown") and m.get("prices_quoted_verbatim", 0) < m["prices_shown"]:
        add("price_unverified", "competitor prices without a verbatim quote",
            f"{m['prices_shown'] - m['prices_quoted_verbatim']} of {m['prices_shown']}",
            "pricing hidden behind sales / script-rendered pages", "fetch pricing pages with a browser")
    if m.get("live_quote_verified") is not None and m["live_quote_verified"] < 1:
        bad = [r for r in live if r["check"] not in ("verified", "not_checkable")]
        add("link_rot", "some cited system quotes could not be re-found on the live page",
            "; ".join(f"{r['check']}: {r['source_url']}" for r in bad[:3]),
            "page changed, login wall or robots.txt since collection", "keep and show the stored snapshot (stored)")
    if m.get("m11_in_acceptable") is False:
        add("verdict_disagreement", f"M11 said {m['m11_verdict']}, team expected {m['acceptable']}",
            "; ".join(_text(r) for r in (sysr.get("m11") or {}).get("reasons", [])[:2]),
            "evidence the team did not weigh, or M11 over-weighting a gap", "inspect reasons; adjust gates")
    agree = _agree((sysr.get("m11") or {}).get("agreement"))
    if agree is not None and agree < 1:
        votes = ((sysr.get("m11") or {}).get("agreement") or {}).get("votes") if isinstance(
            (sysr.get("m11") or {}).get("agreement"), dict) else None
        add("verdict_instability", f"M11 runs disagreed (agreement {agree:.0%})", f"votes: {votes}" if votes else "",
            "borderline evidence", "report low confidence (already done); more runs")
    if m.get("minutes", 0) > 10:
        add("slow", f"validation took {m['minutes']} min", "", "free search pacing and many LLM calls",
            "Tavily key; cache; fewer probe questions")
    if base:
        if m.get("base_quote_verified") is not None and m["base_quote_verified"] < 1:
            add("baseline_hallucination", "baseline quotes not found at their URL",
                f"{m['base_quote_verified']:.0%} verified of {m['base_quote_checked']} ({m.get('base_quote_status')})",
                "the plain model invents or paraphrases quotes and links", "(motivates the system's quote rule)")
        if m.get("base_price_verified") is not None and m["base_price_verified"] < 1:
            add("baseline_price", "baseline prices not found on the competitor page",
                f"{m['base_price_verified']:.0%} verified of {m['base_price_checked']} ({m.get('base_price_status')})",
                "prices from training data, outdated", "(motivates M5 verbatim price quotes)")
    return out


# ----------------------------------------------------------------------------- run
def load_set(path: str) -> tuple[dict, list[dict]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["profile"], data["ideas"]


def run_eval(s: Settings, ideas_path: str = "eval/ideas.json", out_dir: str = "outputs/eval/latest",
             only: list[str] | None = None, baseline: bool = True, summary_only: bool = False,
             recheck: bool = False, system_fn=run_system, baseline_fn=run_baseline, fetch=None, log=print) -> dict:
    from .db import Database
    from .llm import LLM
    profile, ideas = load_set(ideas_path)
    if only:
        ideas = [i for i in ideas if i["id"] in only]
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    for n, idea in enumerate(ideas, 1):
        folder = root / idea["id"]
        folder.mkdir(exist_ok=True)
        prof = {**profile, **idea.get("profile", {})}
        if recheck:                                   # link checks again, no model call
            log(f"[{n}/{len(ideas)}] {idea['id']}: re-checking links ...")
            (folder / "live_quotes.json").unlink(missing_ok=True)
            if (folder / "baseline.json").exists():
                b = recheck_baseline(json.loads((folder / "baseline.json").read_text("utf-8")), fetch)
                (folder / "baseline.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), "utf-8")
        if summary_only and not recheck:
            continue
        if not (folder / "system.json").exists() and not recheck:
            log(f"[{n}/{len(ideas)}] {idea['id']}: system ...")
            sysr = system_fn(s, idea, prof, folder)
            (folder / "system.json").write_text(json.dumps(sysr, ensure_ascii=False, indent=1, default=str), "utf-8")
            log(f"    {'ok' if sysr['ok'] else 'FAILED'} in {sysr['seconds'] / 60:.1f} min, "
                f"M11 {(sysr.get('m11') or {}).get('verdict')}")
        if baseline and not recheck and not (folder / "baseline.json").exists():
            log(f"[{n}/{len(ideas)}] {idea['id']}: baseline ...")
            bst = replace(s, db_path=str(folder / "baseline.db"))
            b = baseline_fn(LLM(bst, Database(bst.db_path)), idea, prof, fetch=fetch)
            (folder / "baseline.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), "utf-8")
        if not (folder / "live_quotes.json").exists() and (folder / "report.json").exists():
            rep = json.loads((folder / "report.json").read_text("utf-8"))
            live = [{**r, "check": check_link(r["source_url"], quote=r["quote"], fetch=fetch)}
                    for r in _evidence_rows(rep)]
            (folder / "live_quotes.json").write_text(json.dumps(live, ensure_ascii=False, indent=1), "utf-8")
    return summarize(root, ideas)


def m11_version(m: dict) -> str:
    """Label of an M11 result: the converter version, prefixed by the prompt when it is not the frozen v3
    ("1.4" = prompt v3 + converter 1.4, "v4-1.4" = prompt v4 + converter 1.4)."""
    conv, prompt = m.get("converter") or "x", m.get("prompt") or "m11_v3"
    return conv if prompt == "m11_v3" else f"{prompt.removeprefix('m11_')}-{conv}"


def separation(rows: list[tuple[dict, dict]]) -> dict:
    """Does M11 tell the groups apart? Share of non-drop verdicts among ideas the team expected to be
    worth pursuing (acceptable includes proceed) vs the others (acceptable includes drop). Every idea
    accepts pivot, so 'within expected' alone rewards always answering pivot; this does not."""
    def share(group):
        done = [m for _, m in group if m.get("verdict")]
        return sum(m["verdict"] != "drop" for m in done), len(done)
    good = [(i, m) for i, m in rows if "proceed" in i.get("acceptable", [])]
    weak = [(i, m) for i, m in rows if "proceed" not in i.get("acceptable", [])]
    (g, gn), (w, wn) = share(good), share(weak)
    return {"good": (g, gn), "weak": (w, wn), "proceed_good": sum(m.get("verdict") == "proceed" for _, m in good),
            "proceed_weak": sum(m.get("verdict") == "proceed" for _, m in weak)}


def _sep_line(name: str, sep: dict) -> str:
    (g, gn), (w, wn) = sep["good"], sep["weak"]
    return (f"- separation, {name}: not drop {g}/{gn} where proceed was acceptable vs {w}/{wn} where it was not; "
            f"proceed {sep['proceed_good']} vs {sep['proceed_weak']}")


def rerun_m11(ideas_path: str = "eval/ideas.json", out_dir: str = "outputs/eval/latest",
               m11_fn=None, log=print) -> str:
    """M11 again on the reports already saved in out_dir (current converter, no other stage
    re-run): isolates the effect of an M11 change. Writes m11_rerun.json per idea and
    m11_rerun.md; returns the markdown."""
    m11_fn = m11_fn or _m11
    _, ideas = load_set(ideas_path)
    root, rows = Path(out_dir), []
    for idea in ideas:
        f = root / idea["id"]
        if not (f / "report.json").exists():
            continue
        log(f"M11 again: {idea['id']} ...")
        new = m11_fn(json.loads((f / "report.json").read_text("utf-8")), idea["id"])
        for name in {"m11_rerun.json", f"m11_rerun_{m11_version(new)}.json"}:   # one copy per version
            (f / name).write_text(json.dumps(new, ensure_ascii=False, indent=1, default=str), "utf-8")
        old = (_read(f / "system.json", {}).get("m11") or {})
        rows.append((idea, old, new))
    ok = lambda m, i: m.get("verdict") in i.get("acceptable", [])  # noqa: E731
    votes = lambda m: ", ".join(f"{k} {v}" for k, v in sorted(((m.get("agreement") or {}).get("votes") or {}).items())) \
        if isinstance(m.get("agreement"), dict) else ""  # noqa: E731
    lines = ["# M11 on the same reports: before vs after", "",
             "Only M11 runs again (same saved M1-M5 reports). Version = converter, prefixed by the prompt when "
             "it is not the frozen v3 (`v4-1.4` = prompt v4 + converter 1.4).", "",
             "| idea | expected | before | votes | after | votes |", "|---|---|---|---|---|---|"]
    for idea, old, new in rows:
        lines.append(f"| {idea['id']} | {'/'.join(idea.get('acceptable', []))} | {old.get('verdict')} | {votes(old)} | "
                     f"{new.get('verdict') or new.get('error', '')[:60]} | {votes(new)} |")

    def dist(ms):
        c: dict[str, int] = {}
        for m in ms:
            c[m.get("verdict") or "error"] = c.get(m.get("verdict") or "error", 0) + 1
        return ", ".join(f"{k} {v}" for k, v in sorted(c.items()))
    conv = {m11_version(r[2]) for r in rows if r[2].get("verdict")}
    lines += ["", f"- version after: {', '.join(sorted(conv)) or '-'}",
              f"- verdicts before: {dist([r[1] for r in rows])}", f"- verdicts after: {dist([r[2] for r in rows])}",
              f"- within expected, before: {sum(ok(o, i) for i, o, _ in rows)}/{len(rows)}",
              f"- within expected, after: {sum(ok(n, i) for i, _, n in rows)}/{len(rows)}",
              _sep_line("before", separation([(i, o) for i, o, _ in rows])),
              _sep_line("after", separation([(i, n) for i, _, n in rows]))]
    md = "\n".join(lines) + "\n"
    if rows:
        for name in {"m11_rerun.md", *(f"m11_rerun_{c}.md" for c in conv)}:
            (root / name).write_text(md, encoding="utf-8")
    return md


def _read(p: Path, default):
    return json.loads(p.read_text("utf-8")) if p.exists() else default


def summarize(root: Path, ideas: list[dict]) -> dict:
    rows, fails, label_rows = [], [], []
    for idea in ideas:
        f = root / idea["id"]
        sysr = _read(f / "system.json", None)
        if sysr is None:
            continue
        rep, base, live = _read(f / "report.json", {}), _read(f / "baseline.json", {}), _read(f / "live_quotes.json", [])
        m = metrics(idea, sysr, rep, base, live)
        rows.append(m)
        fails += failure_cases(idea, sysr, rep, base, live, m)
        for p in (rep.get("pains") or [])[:5]:
            ev = ((p.get("score") or {}).get("evidence") or [{}])[0]
            label_rows.append({"idea": idea["id"], "system": "S", "pain": (p.get("fit") or {}).get("canonical_pain", ""),
                               "quote": ev.get("quote", ""), "url": ev.get("source_url", "")})
        for p in (base.get("pains") or [])[:5]:
            label_rows.append({"idea": idea["id"], "system": "B", "pain": p["pain"], "quote": p["quote"],
                               "url": p["source_url"]})
    if not rows:
        return {"rows": [], "failures": []}
    with open(root / "summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (root / "summary.md").write_text(summary_md(rows), encoding="utf-8")
    (root / "failures.md").write_text(failures_md(fails), encoding="utf-8")
    _write_labels(root, label_rows)
    return {"rows": rows, "failures": fails}


def _write_labels(root: Path, label_rows: list[dict]) -> None:
    """Blinded: A/B assigned at random per idea; the key is kept apart. Existing labels are kept."""
    path, key_path = root / "labels.csv", root / "labels_key.json"
    old = {}
    if path.exists():
        with open(path, newline="", encoding="utf-8") as fh:
            old = {(r["idea"], r["pain"]): r.get("relevant", "") for r in csv.DictReader(fh)}
    key = _read(key_path, {})
    rng = random.Random(42)
    for r in label_rows:
        if r["idea"] not in key:
            key[r["idea"]] = rng.choice([{"S": "A", "B": "B"}, {"S": "B", "B": "A"}])
    key_path.write_text(json.dumps(key, indent=1), encoding="utf-8")
    out = sorted(({"idea": r["idea"], "list": key[r["idea"]][r["system"]], "pain": r["pain"], "quote": r["quote"],
                   "url": r["url"], "relevant": old.get((r["idea"], r["pain"]), "")} for r in label_rows),
                 key=lambda r: (r["idea"], r["list"]))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["idea", "list", "pain", "quote", "url", "relevant"])
        w.writeheader()
        w.writerows(out)


def label_scores(root: Path) -> dict | None:
    """Precision@5 of relevant pains (labels 1/0) per system, once labels.csv is filled in."""
    path, key = root / "labels.csv", _read(root / "labels_key.json", {})
    if not path.exists():
        return None
    got = {"S": [], "B": []}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["relevant"].strip() in ("0", "1") and r["idea"] in key:
                who = next(k for k, v in key[r["idea"]].items() if v == r["list"])
                got[who].append(int(r["relevant"]))
    if not got["S"] and not got["B"]:
        return None
    return {k: {"n": len(v), "precision": round(sum(v) / len(v), 3) if v else None} for k, v in got.items()}


def _mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return round(sum(xs) / len(xs), 3) if xs else None


def _rate(xs):
    xs = [x for x in xs if isinstance(x, bool)]
    return f"{sum(xs)}/{len(xs)}" if xs else "-"


def summary_md(rows: list[dict]) -> str:
    cols = [("id", "idea"), ("minutes", "min"), ("raw_posts", "posts"), ("sources_with_posts", "sources"),
            ("idea_check", "idea check"), ("authors_stating_problem", "authors"), ("pains_reported", "pains"),
            ("product_complaints", "app compl."), ("live_quote_verified", "S quotes live"),
            ("base_quote_verified", "B quotes"), ("base_price_verified", "B prices"),
            ("m11_verdict", "M11"), ("base_verdict", "B verdict"), ("acceptable", "expected"),
            ("system_usd", "S $"), ("base_usd", "B $")]
    lines = ["# Evaluation summary", "",
             "S = system, B = plain-LLM baseline (same model, no tools). Quote / price shares = verified "
             "on the live page among checkable links (app-store review pages are script-rendered and excluded).", "",
             "| " + " | ".join(h for _, h in cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        lines.append("| " + " | ".join("" if r.get(k) is None else str(r.get(k)) for k, _ in cols) + " |")
    agg = {
        "ideas": len(rows), "completed": _rate([r["ok"] for r in rows]),
        "mean minutes": _mean([r["minutes"] for r in rows]),
        "idea check supported": f"{sum(r['idea_check'] == 'supported' for r in rows)}/{len(rows)}",
        "M11 verdict acceptable": _rate([r["m11_in_acceptable"] for r in rows]),
        "baseline verdict acceptable": _rate([r["base_in_acceptable"] for r in rows]),
        "unsupported quotes dropped by the system (total)": sum(r["unsupported_quotes_dropped"] or 0 for r in rows),
        "mean cost per idea, system (USD)": _mean([r["system_usd"] for r in rows]),
        "mean cost per idea, baseline (USD)": _mean([r["base_usd"] for r in rows]),
    }
    lines += ["", "## Aggregate", ""] + [f"- {k}: {v}" for k, v in agg.items()]
    lines += ["", "## Link checks, pooled over all ideas", "",
              "checkable = all links except app-store review pages (script-rendered); "
              "read = pages that could be fetched and read (robots.txt blocks, 404s and errors excluded). "
              "Reddit links are looked up by id in the Arctic Shift archive: wrong_post = the id belongs to "
              "another subreddit, not_found = no such id.", "",
              "| what | verified / checkable | verified / read | status counts |", "|---|---|---|---|"]
    for col, name in (("live_quote_status", "system quotes"), ("base_quote_status", "baseline quotes"),
                      ("base_price_status", "baseline prices")):
        pl = pooled(rows, col)
        if pl["counts"]:
            fmt = lambda a, b: f"{a}/{b} ({a / b:.0%})" if b else "-"  # noqa: E731
            lines.append(f"| {name} | {fmt(pl['verified'], pl['checkable'])} | {fmt(pl['verified'], pl['read'])} | "
                         + ", ".join(f"{k} {v}" for k, v in pl["counts"].items()) + " |")
    verdicts = {}
    for r in rows:
        for who in ("m11_verdict", "base_verdict"):
            if r.get(who):
                verdicts.setdefault(who, {}).setdefault(r[who], 0)
                verdicts[who][r[who]] += 1
    lines += ["", "## Verdict distribution", ""] + [
        f"- {'M11' if k == 'm11_verdict' else 'baseline'}: " + ", ".join(f"{v} {n}" for v, n in sorted(d.items()))
        for k, d in verdicts.items()]
    lines += ["", "Every idea accepts pivot, so 'acceptable' alone rewards always answering pivot. Separation: "
              "not-drop share where proceed was acceptable vs where it was not (a useful judge scores higher on "
              "the left).", ""]
    for who, name in (("m11_verdict", "M11"), ("base_verdict", "baseline")):
        pairs = [({"acceptable": str(r.get("acceptable") or "").split("/")}, {"verdict": r.get(who)}) for r in rows]
        lines.append(_sep_line(name, separation(pairs)))
    return "\n".join(lines) + "\n"


def failures_md(fails: list[dict]) -> str:
    lines = ["# Failure cases (draft from the numbers - check each one and fill in the analysis)", ""]
    by_kind: dict[str, int] = {}
    for f in fails:
        by_kind[f["kind"]] = by_kind.get(f["kind"], 0) + 1
    lines += [f"{len(fails)} candidates: " + ", ".join(f"{k} {v}" for k, v in sorted(by_kind.items())), ""]
    for i, f in enumerate(fails, 1):
        lines += [f"## F{i}. [{f['kind']}] {f['idea']}: {f['symptom']}", "",
                  f"- Evidence: {f['evidence'] or '-'}", f"- Likely cause: {f['likely_cause']}",
                  f"- Possible fix: {f['possible_fix']}", ""]
    return "\n".join(lines)
