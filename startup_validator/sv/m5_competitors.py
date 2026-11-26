"""M5 Competitor scan. Web pages are fetched politely (robots.txt, throttle) and stored
as snapshots; the LLM may only extract from a snapshot, and any quoted price must be
found in it. 'No competitor' is reported with a coverage status, never as 'blue ocean'."""
from __future__ import annotations

import json
import logging
import time
import urllib.robotparser as robotparser
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .config import Settings
from .core.textutil import verify_quote
from .db import Database
from .llm import LLM
from .prompts import M5_EXTRACT_SYSTEM, M5_GAP_SYSTEM, M5_QUERY_SYSTEM
from .schemas import CompetitorExtraction, GapAnalysis, QueryPlan

log = logging.getLogger(__name__)
UA = "StartupValidatorBot/0.1 (student project)"
SKIP_DOMAINS = ("reddit.com", "quora.com", "youtube.com", "facebook.com", "twitter.com", "x.com",
                "linkedin.com", "pinterest.com", "wikipedia.org", "news.ycombinator.com")
_ROBOTS: dict[str, robotparser.RobotFileParser | None] = {}


def _allowed(url: str) -> bool:
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _ROBOTS:
        rp = robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=10)
            if r.status_code == 200:
                rp.parse(r.text.splitlines())
                _ROBOTS[base] = rp
            else:  # no robots.txt (4xx) -> allowed; server errors -> be conservative
                _ROBOTS[base] = None if r.status_code < 500 else rp
                if r.status_code >= 500:
                    rp.parse(["User-agent: *", "Disallow: /"])
        except requests.RequestException:
            rp.parse(["User-agent: *", "Disallow: /"])
            _ROBOTS[base] = rp
    rp = _ROBOTS[base]
    return True if rp is None else rp.can_fetch(UA, url)


def fetch_page(url: str) -> tuple[str, BeautifulSoup] | None:
    if not _allowed(url):
        log.info("robots.txt disallows %s", url)
        return None
    time.sleep(1.0)
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            return None
    except requests.RequestException:
        return None
    soup = BeautifulSoup(r.text, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    return soup.get_text(" ", strip=True)[:20000], soup


def pricing_link(url: str, soup: BeautifulSoup) -> str | None:
    host = urlparse(url).netloc
    for a in soup.find_all("a", href=True):
        if "pricing" in (a["href"] + a.get_text()).lower():
            full = urljoin(url, a["href"])
            if urlparse(full).netloc == host:
                return full
    return None


def web_search(query: str, n: int = 8) -> list[dict]:
    try:
        from ddgs import DDGS
    except ImportError:  # older package name
        from duckduckgo_search import DDGS
    try:
        return list(DDGS().text(query, max_results=n))
    except Exception as e:
        log.warning("web search failed for %r: %s", query, e)
        return []


def _snapshot(db: Database, url: str, text: str) -> None:
    db.execute("INSERT OR REPLACE INTO snapshots(url, text, fetched_at) VALUES (?,?,?)",
               (url, text, datetime.now(timezone.utc).isoformat()))


def _extract(llm: LLM, s: Settings, pain: str, url: str, text: str) -> dict | None:
    c = llm.parse(CompetitorExtraction, M5_EXTRACT_SYSTEM,
                  f"Pain point: {pain}\nURL: {url}\nSNAPSHOT:\n{text[:12000]}", model=s.model_main)
    if c.category == "not_relevant":
        return None
    d = c.model_dump()
    if d["pricing_quote"] and not verify_quote(text, d["pricing_quote"])[0]:
        d.update(pricing_quote="", price_model="unknown", pricing_summary="unverified (quote not in page)")
    elif not d["pricing_quote"]:
        d.update(price_model="unknown", pricing_summary="not published")
    d["source_url"] = url
    return d


def run_competitors(llm: LLM, db: Database, s: Settings, top: int = 3) -> list[dict]:
    from google_play_scraper import Sort, app as play_app, reviews, search as play_search
    ideas = sorted((json.loads(r["data"]) for r in db.query("SELECT data FROM fit_results")),
                   key=lambda r: r["combined"], reverse=True)[:top]
    if not ideas:
        raise SystemExit("No fit results. Run match first.")
    summary = []
    for idea in ideas:
        cid, pain = idea["cluster_id"], idea["canonical_pain"]
        db.execute("DELETE FROM competitors WHERE cluster_id=?", (cid,))
        plan = llm.parse(QueryPlan, M5_QUERY_SYSTEM,
                         f"Pain: {pain}\nSolution concept: {idea['solution_concept']}", model=s.model_mini)
        queries = [q for q in plan.queries if q.strip()][:6]
        sources, found, seen, play_ids = set(), [], set(), []

        for q in queries:
            for hit in web_search(q):
                url, host = hit.get("href", ""), urlparse(hit.get("href", "")).netloc
                if url and host not in seen and not any(d in host for d in SKIP_DOMAINS):
                    seen.add(host)
                    sources.add("web")
                    found.append(url)
            try:
                for a in play_search(q, lang="en", country="sg", n_hits=3):
                    sources.add("playstore")
                    if a["appId"] not in play_ids:
                        play_ids.append(a["appId"])
            except Exception as e:
                log.warning("play search failed: %s", e)

        comps = []
        for url in found[:s.max_web_pages]:
            page = fetch_page(url)
            if not page:
                continue
            text, soup = page
            link = pricing_link(url, soup)
            if link and (pp := fetch_page(link)):
                text += "\n\nPRICING PAGE:\n" + pp[0]
            _snapshot(db, url, text)
            if d := _extract(llm, s, pain, url, text):
                comps.append(d)
        for app_id in play_ids[:s.max_play_apps]:
            try:
                a = play_app(app_id, lang="en", country="sg")
            except Exception:
                continue
            text = (f"{a.get('title')}. {a.get('description', '')}\nFree: {a.get('free')}. "
                    f"Price: {a.get('price')}. In-app purchases: {a.get('offersIAP')}. "
                    f"Installs: {a.get('installs')}. Rating: {a.get('score')}.")
            url = f"https://play.google.com/store/apps/details?id={app_id}"
            _snapshot(db, url, text)
            if d := _extract(llm, s, pain, url, text):
                d["play_app_id"] = app_id
                comps.append(d)
        for d in comps:
            db.execute("INSERT INTO competitors(cluster_id, source_url, data) VALUES (?,?,?)",
                       (cid, d["source_url"], json.dumps(d, ensure_ascii=False)))

        # Gap analysis from 1-2 star reviews of the Play competitors
        revs: dict[str, dict] = {}
        for d in [c for c in comps if c.get("play_app_id")][:3]:
            for sc in (1, 2):
                try:
                    res, _ = reviews(d["play_app_id"], lang="en", country="sg",
                                     sort=Sort.NEWEST, count=40, filter_score_with=sc)
                except Exception:
                    continue
                for r in res:
                    if r.get("content"):
                        revs[r["reviewId"]] = {"text": r["content"], "app": d["name"],
                                               "url": f"https://play.google.com/store/apps/details?id="
                                                      f"{d['play_app_id']}&reviewId={r['reviewId']}"}
        gaps = []
        if revs:
            listing = "\n".join(f"[{k}] {v['text'][:400]}" for k, v in list(revs.items())[:80])
            ga = llm.parse(GapAnalysis, M5_GAP_SYSTEM, f"Pain: {pain}\n\n{listing}", model=s.model_main)
            for g in ga.gaps:
                r = revs.get(g.review_id)
                if r and verify_quote(r["text"], g.quote)[0]:
                    gaps.append({"gap": g.gap, "quote": g.quote, "app": r["app"], "source_url": r["url"]})

        direct = sum(c["category"] == "direct" for c in comps)
        subs = sum(c["category"] == "indirect_substitute" for c in comps)
        if len(queries) < s.min_queries or len(sources) < 2:
            coverage = "insufficient_coverage"
        elif direct:
            coverage = "competitors_found"
        elif subs:
            coverage = "substitutes_only"
        else:
            coverage = "none_found_after_adequate_search"  # NOT proof of an open market
        out = {"cluster_id": cid, "canonical_pain": pain, "queries": queries,
               "sources": sorted(sources), "coverage": coverage, "n_direct": direct,
               "n_substitutes": subs, "gaps": gaps}
        db.put_json("gaps", "cluster_id", cid, out)
        summary.append(out)
    return summary
