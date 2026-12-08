"""M5 Competitor Scan.
Workflow: search candidates with pain + solution keywords -> fetch the official site and
pricing page (robots.txt respected) -> LLM extracts {name, features, price, target_user,
source_url} -> find unsolved gaps in competitors' 1-2 star reviews.
Output: competitor matrix (features x price) and differentiation gaps.

Rules enforced in code:
  * every page is stored as a snapshot; the LLM only reads the snapshot;
  * a price must be quoted verbatim from the snapshot, otherwise it is "unknown";
  * a gap must quote a review that exists, otherwise it is dropped;
  * "no competitor found" is a coverage status, never a claim of an open market;
  * products that do not serve the pain's core scenario (is_relevant_competitor=false,
    e.g. a subscription manager for a bill-splitting pain) are filtered out of the
    table and matrix and listed separately for audit.
Network functions are module-level so tests can replace them."""
from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.robotparser as robotparser
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .config import Settings
from .db import Database
from .llm import LLM, StructureError
from .m4_fit import load_fits
from .prompts import M5_EXTRACT_SYSTEM, M5_FEATURE_SYSTEM, M5_GAP_SYSTEM, M5_QUERY_SYSTEM
from .schemas import CompetitorExtraction, FeatureGroups, GapAnalysis, QueryPlan
from .textutil import quote_ok

log = logging.getLogger(__name__)
UA = "StartupValidatorBot/0.1 (student project; polite crawler)"
SKIP_DOMAINS = ("reddit.com", "quora.com", "youtube.com", "facebook.com", "twitter.com", "x.com",
                "linkedin.com", "pinterest.com", "wikipedia.org", "news.ycombinator.com",
                "tiktok.com", "instagram.com", "medium.com")
_ROBOTS: dict[str, robotparser.RobotFileParser | None] = {}
COUNTRY = "sg"


# ------------------------------------------------------------------ network helpers
def robots_allowed(url: str) -> bool:
    p = urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _ROBOTS:
        rp = robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=10)
            if r.status_code == 200:
                rp.parse(r.text.splitlines())
                _ROBOTS[base] = rp
            elif r.status_code < 500:          # no robots.txt -> allowed
                _ROBOTS[base] = None
            else:                              # server error -> be conservative
                rp.parse(["User-agent: *", "Disallow: /"])
                _ROBOTS[base] = rp
        except requests.RequestException:
            rp.parse(["User-agent: *", "Disallow: /"])
            _ROBOTS[base] = rp
    rp = _ROBOTS[base]
    return True if rp is None else rp.can_fetch(UA, url)


def fetch_page(url: str, delay: float = 1.0) -> tuple[str, list[tuple[str, str]]] | None:
    """Returns (visible text, [(href, link text)]) or None if blocked / failed."""
    if not robots_allowed(url):
        log.info("robots.txt disallows %s", url)
        return None
    time.sleep(delay)
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=15)
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            return None
    except requests.RequestException:
        return None
    soup = BeautifulSoup(r.text, "html.parser")
    for t in soup(["script", "style", "noscript", "svg"]):
        t.decompose()
    links = [(urljoin(url, a["href"]), a.get_text(" ", strip=True)) for a in soup.find_all("a", href=True)]
    return soup.get_text(" ", strip=True)[:20000], links


def web_search(query: str, n: int = 8) -> list[dict]:
    """[{href, title}]: Tavily when TAVILY_API_KEY is set (free tier), otherwise DuckDuckGo via ddgs."""
    import os
    from . import m2_web
    try:
        hits = m2_web.search_query(query, n, os.environ.get("TAVILY_API_KEY", ""))   # same spacing, retries
        return [{"href": h["url"], "title": h["title"]} for h in hits]                # and cache as M2
    except Exception as e:  # noqa: BLE001
        log.warning("web search failed for %r: %s", query, e)
        return []


SEARCH_FAILURES: list[dict] = []   # store searches that failed (read by M2 auto-collect for its messages)


def store_search(query: str, n: int = 3) -> list[dict]:
    """App-store candidates: [{store, app_id, url, snapshot}] from Google Play and Apple."""
    out = []
    try:
        from google_play_scraper import app as play_app, search as play_search
        for a in play_search(query, lang="en", country=COUNTRY, n_hits=n):
            try:
                d = play_app(a["appId"], lang="en", country=COUNTRY)
            except Exception:  # noqa: BLE001
                d = a
            out.append({"store": "googleplay", "app_id": a["appId"],
                        "url": f"https://play.google.com/store/apps/details?id={a['appId']}",
                        "snapshot": (f"{d.get('title')}. {d.get('description') or d.get('summary') or ''}\n"
                                     f"Free: {d.get('free')}. Price: {d.get('price')} {d.get('currency') or ''}. "
                                     f"In-app purchases: {d.get('offersIAP')} {d.get('inAppProductPrice') or ''}. "
                                     f"Installs: {d.get('installs')}. Rating: {d.get('score')}.")})
    except Exception as e:  # noqa: BLE001
        log.warning("play search failed for %r: %s", query, e)
        SEARCH_FAILURES.append({"store": "googleplay", "query": query, "error": f"{type(e).__name__}: {e}"})
    try:
        r = requests.get("https://itunes.apple.com/search",
                         params={"term": query, "entity": "software", "country": COUNTRY, "limit": n},
                         timeout=15)
        r.raise_for_status()
        for a in r.json().get("results", []):
            out.append({"store": "appstore", "app_id": str(a["trackId"]), "url": a.get("trackViewUrl", ""),
                        "snapshot": (f"{a.get('trackName')}. {a.get('description', '')}\n"
                                     f"Price: {a.get('formattedPrice')}. Rating: {a.get('averageUserRating')} "
                                     f"({a.get('userRatingCount')} ratings).")})
    except Exception as e:  # noqa: BLE001
        log.warning("apple search failed for %r: %s", query, e)
        SEARCH_FAILURES.append({"store": "appstore", "query": query, "error": f"{type(e).__name__}: {e}"})
    return out


def store_low_reviews(store: str, app_id: str, per_score: int = 40) -> list[dict]:
    """1-2 star reviews: [{review_id, text, url}]."""
    out = []
    if store == "googleplay":
        from google_play_scraper import Sort, reviews
        for sc in (1, 2):
            try:
                res, _ = reviews(app_id, lang="en", country=COUNTRY, sort=Sort.NEWEST,
                                 count=per_score, filter_score_with=sc)
            except Exception:  # noqa: BLE001
                continue
            out += [{"review_id": f"play_{r['reviewId']}", "text": r["content"],
                     "url": f"https://play.google.com/store/apps/details?id={app_id}&reviewId={r['reviewId']}"}
                    for r in res if r.get("content")]
    elif store == "appstore":
        url = f"https://itunes.apple.com/{COUNTRY}/rss/customerreviews/page=1/id={app_id}/sortby=mostrecent/json"
        try:
            entries = requests.get(url, timeout=15).json().get("feed", {}).get("entry", [])
        except Exception:  # noqa: BLE001
            entries = []
        if isinstance(entries, dict):
            entries = [entries]
        for e in entries:
            if "im:rating" in e and int(e["im:rating"]["label"]) <= 2:
                out.append({"review_id": f"apple_{e['id']['label']}",
                            "text": f"{e.get('title', {}).get('label', '')}\n{e.get('content', {}).get('label', '')}",
                            "url": f"https://apps.apple.com/{COUNTRY}/app/id{app_id}?see-all=reviews"})
    return out


# ------------------------------------------------------------------ pipeline pieces
def pricing_link(page_url: str, links: list[tuple[str, str]]) -> str | None:
    host = urlparse(page_url).netloc
    for href, text in links:
        if "pricing" in (href + " " + text).lower() or "price" in text.lower():
            if urlparse(href).netloc == host and href.rstrip("/") != page_url.rstrip("/"):
                return href
    return None


def snapshot(db: Database, url: str, text: str) -> None:
    db.execute("INSERT OR REPLACE INTO snapshots(url, text, fetched_at) VALUES (?,?,?)",
               (url, text, datetime.now(timezone.utc).isoformat()))


def extract_competitor(llm: LLM, pain: str, url: str, text: str) -> dict | None:
    try:
        c = llm.json(CompetitorExtraction, M5_EXTRACT_SYSTEM,
                     f"Pain point: {pain}\nURL: {url}\nSNAPSHOT:\n{text[:12000]}", purpose="m5_extract")
    except StructureError as e:
        log.warning("competitor extraction failed for %s: %s", url, e)
        return None
    d = c.model_dump()
    if c.category == "not_relevant":       # unrelated page: goes to the filtered list, not the matrix
        d["is_relevant_competitor"] = False
    if d["pricing_quote"] and not quote_ok(text, d["pricing_quote"]):
        d.update(pricing_quote="", price_model="unknown", price="unknown (quoted price not found on page)",
                 price_verified=False)
    elif not d["pricing_quote"]:
        d.update(price_model="unknown", price="not published", price_verified=False)
    else:
        d["price_verified"] = True
    d["source_url"] = url
    return d


def split_relevant(comps: list[dict]) -> tuple[list[dict], list[dict]]:
    """Relevance guard: only products that serve the pain's core scenario enter the
    competitor table, the feature matrix, feature grouping and gap analysis. The others
    are kept (name, category, source) in the scan for audit."""
    keep = [c for c in comps if c.get("is_relevant_competitor", True)]
    dropped = [{"name": c["name"], "category": c["category"], "source_url": c["source_url"]}
               for c in comps if not c.get("is_relevant_competitor", True)]
    return keep, dropped


def coverage_status(n_queries: int, sources: set[str], n_direct: int, n_subs: int, min_queries: int) -> str:
    if n_queries < min_queries or len(sources) < 2:
        return "insufficient_coverage"
    if n_direct:
        return "competitors_found"
    if n_subs:
        return "substitutes_only"
    return "none_found_after_adequate_search"   # NOT proof of an open market


def find_gaps(llm: LLM, pain: str, reviews: dict[str, dict]) -> list[dict]:
    if not reviews:
        return []
    listing = "\n".join(f"[{k}] {v['text'][:400]}" for k, v in list(reviews.items())[:80])
    try:
        ga = llm.json(GapAnalysis, M5_GAP_SYSTEM, f"Pain: {pain}\n\n{listing}", purpose="m5_gaps",
                      max_tokens=4096)   # long gap lists were cut off at the 2048 default
    except StructureError as e:
        log.warning("gap analysis failed: %s", e)
        return []
    out = []
    for g in ga.gaps:
        r = reviews.get(g.review_id)
        if r and quote_ok(r["text"], g.quote):
            out.append({"gap": g.gap, "quote": g.quote, "competitor": r["competitor"],
                        "review_id": g.review_id, "source_url": r["url"]})
    return out


def scan_one(llm: LLM, db: Database, s: Settings, idea: dict) -> dict:
    cid, pain = idea["cluster_id"], idea["canonical_pain"]
    plan = llm.json(QueryPlan, M5_QUERY_SYSTEM,
                    f"Pain: {pain}\nSolution concept: {idea.get('solution_concept', '')}",
                    purpose="m5_queries")
    queries = list(dict.fromkeys(q.strip() for q in plan.queries if q.strip()))[:6]
    n = max(1, min(s.workers, 6))
    sources: set[str] = set()
    web_urls, seen_hosts, apps = [], set(), {}
    # Searches, page reads and extractions run in parallel; results are used in the original order,
    # so the outcome is the same as one after the other. Each page is on a different host (one page
    # per host), and the free web search keeps its own spacing (m2_web), so no site is hit harder.
    for q, (web_hits, store_hits) in zip(queries, _pmap(lambda q: (web_search(q), store_search(q)), queries, n)):
        for hit in web_hits:
            url = hit.get("href", "")
            host = urlparse(url).netloc
            if url.startswith("http") and host not in seen_hosts and not any(d in host for d in SKIP_DOMAINS):
                seen_hosts.add(host)
                web_urls.append(url)
                sources.add("web")
        for a in store_hits:
            apps.setdefault((a["store"], a["app_id"]), a)
            sources.add(a["store"])

    def from_page(url: str) -> dict | None:
        page = fetch_page(url, s.fetch_delay)
        if not page:
            return None
        text, links = page
        link = pricing_link(url, links)
        if link and (pp := fetch_page(link, s.fetch_delay)):
            text += "\n\nPRICING PAGE (" + link + "):\n" + pp[0]
        snapshot(db, url, text)
        return extract_competitor(llm, pain, url, text)

    def from_app(item) -> dict | None:
        (store, app_id), a = item
        if not a["url"]:
            return None
        snapshot(db, a["url"], a["snapshot"])
        d = extract_competitor(llm, pain, a["url"], a["snapshot"])
        if d:
            d.update(store=store, app_id=app_id)
        return d

    comps = [d for d in _pmap(from_page, web_urls[:s.max_web_pages], n) if d]
    comps += [d for d in _pmap(from_app, list(apps.items())[:s.max_store_apps], n) if d]

    comps, filtered = split_relevant(comps)
    db.execute("DELETE FROM competitors WHERE cluster_id=?", (cid,))
    for d in comps:
        db.execute("INSERT INTO competitors(cluster_id, source_url, data) VALUES (?,?,?)",
                   (cid, d["source_url"], json.dumps(d, ensure_ascii=False)))

    reviews: dict[str, dict] = {}
    stores = [c for c in comps if c.get("store")][:3]
    for d, revs in zip(stores, _pmap(lambda d: store_low_reviews(d["store"], d["app_id"]), stores, 3)):
        for r in revs:
            reviews[r["review_id"]] = {**r, "competitor": d["name"]}
    gaps = find_gaps(llm, pain, reviews)

    n_direct = sum(c["category"] == "direct" for c in comps)
    n_subs = sum(c["category"] == "indirect_substitute" for c in comps)
    scan = {"cluster_id": cid, "canonical_pain": pain, "queries": queries, "sources": sorted(sources),
            "coverage": coverage_status(len(queries), sources, n_direct, n_subs, s.min_queries),
            "n_direct": n_direct, "n_substitutes": n_subs, "n_reviews_read": len(reviews),
            "filtered_not_relevant": filtered,
            "gaps": gaps, "matrix": competitor_matrix(comps, group_features(llm, pain, comps))}
    db.put_json("scans", "cluster_id", cid, scan)
    return scan


def _fkey(f: str) -> str:
    return " ".join(f.split()).lower()


def group_features(llm: LLM, pain: str, comps: list[dict], max_groups: int = 10) -> list[dict] | None:
    """LLM maps raw feature strings onto shared categories. Code keeps only raw strings that
    really appear in some competitor's list, each in at most one group. None on failure."""
    raw = list(dict.fromkeys(f.strip() for c in comps for f in c["features"] if f.strip()))
    if len(comps) < 2 or not raw:
        return None
    listing = "\n".join(f"- {f}" for f in raw)
    try:
        out = llm.json(FeatureGroups, M5_FEATURE_SYSTEM, f"Pain: {pain}\n\nRaw features:\n{listing}",
                       purpose="m5_features")
    except StructureError as e:
        log.warning("feature grouping failed, using exact names: %s", e)
        return None
    known, used, groups = {_fkey(f) for f in raw}, set(), []
    for g in out.groups[:max_groups]:
        members = [_fkey(f) for f in g.raw_features if _fkey(f) in known and _fkey(f) not in used]
        if g.name.strip() and members:
            used.update(members)
            groups.append({"name": g.name.strip(), "raw_features": members})
    return groups or None


def competitor_matrix(comps: list[dict], groups: list[dict] | None = None, max_features: int = 10) -> dict:
    """Features x price matrix. With groups: columns are normalised feature categories and a
    cell is true if the competitor lists any raw feature of that category. Without groups:
    the most common exact feature names (case-insensitive)."""
    if groups is None:
        counts: dict[str, int] = {}
        for c in comps:
            for f in {_fkey(f) for f in c["features"] if f.strip()}:
                counts[f] = counts.get(f, 0) + 1
        top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:max_features]
        groups = [{"name": f, "raw_features": [f]} for f, _ in top]
        normalised = False
    else:
        normalised = True
    rows = []
    for c in comps:
        have = {_fkey(f) for f in c["features"]}
        rows.append({"name": c["name"], "category": c["category"], "price": c["price"],
                     "price_model": c["price_model"], "price_verified": c.get("price_verified", False),
                     "source_url": c["source_url"],
                     "features": {g["name"]: bool(have & set(g["raw_features"])) for g in groups}})
    # order columns by how many competitors offer them (most common first)
    cols = sorted((g["name"] for g in groups), key=lambda n: -sum(r["features"][n] for r in rows))
    return {"feature_columns": cols[:max_features], "normalised": normalised,
            "groups": groups, "rows": rows}


def run_competitors(llm: LLM, db: Database, s: Settings, top: int = 3) -> list[dict]:
    # The best-ranked cluster that states the founder's own idea first, then the best combined.
    fits = load_fits(db, selected_only=True)
    first = [f for f in fits if f.get("matches_idea")][:1]
    ideas = (first + [f for f in fits if f not in first])[:top]
    if not ideas:
        raise SystemExit("No fit results. Run match first.")
    # Start from a clean slate: cluster ids change between clustering runs, so scans of
    # clusters that no longer exist must not linger (they would inflate report counts).
    db.execute("DELETE FROM competitors")
    db.execute("DELETE FROM scans")
    # The pains are scanned in parallel (independent searches, pages and LLM calls), in their order.
    return _pmap(lambda idea: scan_one(llm, db, s, idea), ideas, len(ideas))


def _pmap(fn, xs: list, workers: int) -> list:
    """list(map(fn, xs)) on a small thread pool; results keep the order of xs."""
    if len(xs) <= 1 or workers <= 1:
        return [fn(x) for x in xs]
    with ThreadPoolExecutor(max_workers=min(workers, len(xs))) as ex:
        return list(ex.map(fn, xs))


def load_scan(db: Database, cluster_id: str) -> tuple[dict | None, list[dict]]:
    comps = [json.loads(r["data"]) for r in
             db.query("SELECT data FROM competitors WHERE cluster_id=? ORDER BY id", (cluster_id,))]
    return db.get_json("scans", "cluster_id", cluster_id), comps

