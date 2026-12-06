"""M2 free web sources for auto-collect: web search, Stack Exchange, forum and review pages.

  search_web          Tavily when TAVILY_API_KEY is set (free tier), otherwise DuckDuckGo (no key).
                      Search results only say WHERE to look: their snippets are never stored as
                      evidence; the page itself is fetched and only its own text is kept.
  collect_stackexchange  official API (no key needed; STACKEXCHANGE_KEY raises the daily quota).
  collect_web         fetch the pages a web search found and turn them into posts:
                        - Discourse forums -> every post of the topic (author per post)
                        - Trustpilot       -> 1-3 star reviews (author per review)
                        - any other page   -> main text split into blocks, and the whole SITE
                                              counts as ONE author, so a long article cannot pose
                                              as many users.
                      robots.txt is respected; social sites and app stores are skipped (they have
                      their own collectors or forbid crawling).

source_url, platform, date and author hash are written by code, never by the LLM."""
from __future__ import annotations

import json
import logging
import re
import time
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from .config import Settings
from .m2_collect import MIN_CHARS, HTTP_TIMEOUT, RawPost, _fail, _html_to_text
from .textutil import hash_author, iso_date, sha256_tag

log = logging.getLogger(__name__)
UA = "StartupValidatorBot/0.1 (student project; polite crawler)"

# Stack Exchange sites the planner may choose (api_site_parameter values).
SE_SITES = (
    "stackoverflow", "superuser", "softwarerecs", "webapps", "android", "apple", "money", "workplace",
    "freelancing", "pm", "ux", "diy", "cooking", "parenting", "travel", "expatriates", "academia",
    "writing", "literature", "photo", "gaming", "fitness", "health", "law", "serverfault", "webmasters",
    "dba", "datascience", "music", "bicycles", "pets", "gardening", "outdoors", "electronics",
    "softwareengineering", "salesforce", "sharepoint", "sustainability", "interpersonal", "productivity",
)
# Sites not crawled by collect_web: collected elsewhere, or crawling is forbidden / pointless.
WEB_SKIP = ("reddit.com", "quora.com", "youtube.com", "facebook.com", "twitter.com", "x.com", "linkedin.com",
            "pinterest.com", "wikipedia.org", "news.ycombinator.com", "tiktok.com", "instagram.com",
            "play.google.com", "apps.apple.com", "itunes.apple.com", "stackexchange.com", "stackoverflow.com",
            "superuser.com", "serverfault.com", "askubuntu.com", "amazon.", "g2.com", "capterra.com",
            "yelp.com", "google.com")
MAX_BLOCK = 1500          # characters per generic-page post
SEARCH_FAILURES: list[dict] = []


# ------------------------------------------------------------------ search
def _tavily(key: str, query: str, n: int) -> list[dict]:
    r = requests.post("https://api.tavily.com/search", json={"query": query, "max_results": n,
                                                             "search_depth": "basic"},
                      headers={"Authorization": f"Bearer {key}"}, timeout=HTTP_TIMEOUT)
    r.raise_for_status()
    return [{"url": h.get("url", ""), "title": h.get("title", "")} for h in r.json().get("results", [])]


def _ddg(query: str, n: int) -> list[dict]:
    try:
        from ddgs import DDGS
    except ImportError:  # pragma: no cover
        from duckduckgo_search import DDGS
    return [{"url": h.get("href", ""), "title": h.get("title", "")} for h in DDGS().text(query, max_results=n)]


def search_provider(s: Settings) -> str:
    return "tavily" if s.tavily_api_key else "duckduckgo"


def search_web(s: Settings, query: str, n: int = 8) -> list[dict]:
    """[{url, title}]. Raises on failure so the caller can explain it."""
    hits = _tavily(s.tavily_api_key, query, n) if s.tavily_api_key else _ddg(query, n)
    return [h for h in hits if h["url"].startswith("http")][:n]


# ------------------------------------------------------------------ Stack Exchange
def collect_stackexchange(s: Settings, queries: list[str], sites: list[str], per_query: int = 30) -> list[RawPost]:
    out = []
    for site in sites:
        for q in queries:
            params = {"q": q, "site": site, "order": "desc", "sort": "relevance", "filter": "withbody",
                      "pagesize": min(per_query, 100)}
            if s.stackexchange_key:
                params["key"] = s.stackexchange_key
            try:
                r = requests.get("https://api.stackexchange.com/2.3/search/advanced", params=params,
                                 headers={"User-Agent": UA}, timeout=HTTP_TIMEOUT)
                data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
                if r.status_code != 200 or data.get("error_id"):
                    raise RuntimeError(f"{r.status_code} {data.get('error_name', '')} {data.get('error_message', '')}"
                                       .strip())
            except Exception as e:  # noqa: BLE001
                _fail("stackexchange", f"{site}: {q}", e)
                continue
            for it in data.get("items", []):
                text = f"{_html_to_text(it.get('title', ''))}\n{_html_to_text(it.get('body', ''))}".strip()
                if len(text) < MIN_CHARS:
                    continue
                owner = it.get("owner") or {}
                out.append(RawPost(f"se_{site}_{it['question_id']}", "stackexchange", it.get("link", ""), text,
                                   iso_date(it.get("creation_date")),
                                   hash_author(f"{site}:{owner.get('user_id') or owner.get('display_name')}"
                                               if owner else None, s.author_salt),
                                   None, f"{site}: {q}"))
            if data.get("backoff"):          # the API asks clients to wait
                time.sleep(min(int(data["backoff"]), 10))
    return out


# ------------------------------------------------------------------ pages
def skip_url(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return (not host or any(d in host for d in WEB_SKIP) or url.lower().split("?")[0].endswith(
        (".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".zip")))


def fetch_html(url: str, delay: float = 1.0) -> str | None:
    """Raw HTML/JSON text, or None when robots.txt forbids it or the fetch fails (that is normal)."""
    from .m5_competitors import robots_allowed
    if not robots_allowed(url):
        log.info("robots.txt disallows %s", url)
        return None
    time.sleep(delay)
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=15)
    except requests.RequestException as e:
        log.info("fetch failed %s: %s", url, e)
        return None
    ctype = r.headers.get("content-type", "")
    if r.status_code != 200 or not ("html" in ctype or "json" in ctype):
        return None
    return r.text


def _domain(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def _discourse_json_url(url: str) -> str:
    m = re.match(r"(https?://[^/]+(?:/[^?#]*)?/t/[^/?#]+/\d+)", url)
    if m:
        return m.group(1) + ".json"
    m = re.match(r"(https?://[^/]+(?:/[^?#]*)?/t/\d+)", url)
    return (m.group(1) + ".json") if m else ""


def parse_discourse(s: Settings, url: str, data: dict, limit: int = 30) -> list[RawPost]:
    dom, out = _domain(url), []
    title = data.get("title") or ""
    base = url.split("/t/")[0]
    for p in (data.get("post_stream") or {}).get("posts", [])[:limit]:
        text = _html_to_text(p.get("cooked", ""))
        if p.get("post_number") == 1 and title:
            text = f"{title}\n{text}"
        if len(text) < MIN_CHARS:
            continue
        link = f"{base}/t/{data.get('slug', 'topic')}/{data.get('id', p.get('topic_id'))}/{p.get('post_number', 1)}"
        out.append(RawPost(f"forum_{sha256_tag(dom + str(p.get('id')))[7:23]}", "forum", link, text,
                           iso_date(p.get("created_at")), hash_author(f"{dom}:{p.get('username')}", s.author_salt),
                           None, f"web: {dom}"))
    return out


def parse_trustpilot(s: Settings, url: str, html: str, max_rating: int = 3) -> list[RawPost]:
    soup = BeautifulSoup(html, "html.parser")
    tag = soup.find("script", id="__NEXT_DATA__")
    if not tag or not tag.string:
        return []
    try:
        reviews = json.loads(tag.string)["props"]["pageProps"].get("reviews") or []
    except (ValueError, KeyError, TypeError):
        return []
    out = []
    for rv in reviews:
        rating = rv.get("rating")
        if rating is not None and rating > max_rating:
            continue
        text = f"{rv.get('title') or ''}\n{rv.get('text') or ''}".strip()
        if len(text) < MIN_CHARS:
            continue
        consumer = rv.get("consumer") or {}
        out.append(RawPost(f"trustpilot_{rv.get('id')}", "trustpilot", f"https://www.trustpilot.com/reviews/{rv.get('id')}",
                           text, iso_date((rv.get("dates") or {}).get("publishedDate")),
                           hash_author(consumer.get("id") or consumer.get("displayName"), s.author_salt),
                           rating, f"web: {_domain(url)}"))
    return out


def parse_generic(s: Settings, url: str, html: str, max_blocks: int = 8) -> list[RawPost]:
    soup = BeautifulSoup(html, "html.parser")
    date = None
    meta = soup.find("meta", attrs={"property": "article:published_time"}) or soup.find("meta", attrs={"name": "date"})
    if meta and meta.get("content"):
        date = iso_date(meta["content"])
    elif (t := soup.find("time", attrs={"datetime": True})) is not None:
        date = iso_date(t["datetime"])
    for t in soup(["script", "style", "noscript", "svg", "nav", "header", "footer", "aside", "form", "button"]):
        t.decompose()
    root = soup.find("article") or soup.find("main") or soup.body or soup
    paras = []
    for el in root.find_all(["p", "li", "blockquote"]):
        if el.find_parent(["blockquote"]) is not None and el.name != "blockquote":
            continue
        txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
        if len(txt) >= 60 and txt not in paras:
            paras.append(txt)
    blocks, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) + 1 > MAX_BLOCK:
            blocks.append(cur)
            cur = ""
        cur = f"{cur}\n{p}" if cur else p[:MAX_BLOCK]
    if cur:
        blocks.append(cur)
    dom = _domain(url)
    author = hash_author(f"site:{dom}", s.author_salt)        # the whole site is one author
    return [RawPost(f"web_{sha256_tag(url + str(i))[7:23]}", "web", url, b, date, author, None, f"web: {dom}")
            for i, b in enumerate(blocks[:max_blocks]) if len(b) >= MIN_CHARS]


def page_posts(s: Settings, url: str, delay: float = 1.0) -> tuple[str, list[RawPost]]:
    """(kind, posts) for one search hit; kind in discourse / trustpilot / page / unreadable."""
    html = fetch_html(url, delay)
    if not html:
        return "unreadable", []
    host = _domain(url)
    if host.endswith("trustpilot.com") and "/review/" in url:
        return "trustpilot", parse_trustpilot(s, url, html)
    if 'content="Discourse' in html[:5000] and (jurl := _discourse_json_url(url)):
        raw = fetch_html(jurl, delay)
        try:
            data = json.loads(raw) if raw else None
        except ValueError:
            data = None
        if data:
            return "discourse", parse_discourse(s, url, data)
    return "page", parse_generic(s, url, html)


def collect_web(s: Settings, queries: list[str], results_per_query: int, max_pages: int,
                seen_urls: set[str], delay: float = 1.0) -> tuple[list[RawPost], list[dict]]:
    """Search each query, then read up to max_pages new pages. Returns (posts, pages read)."""
    urls: list[str] = []
    for q in queries:
        try:
            hits = search_web(s, q, results_per_query)
        except Exception as e:  # noqa: BLE001
            _fail("web", q, f"{type(e).__name__}: {e}")
            continue
        for h in hits:
            u = h["url"].split("#")[0]
            if u not in seen_urls and u not in urls and not skip_url(u):
                urls.append(u)
    posts, pages = [], []
    for u in urls[:max_pages]:
        seen_urls.add(u)
        kind, got = page_posts(s, u, delay)
        pages.append({"url": u, "kind": kind, "posts": len(got)})
        posts += got
    return posts, pages
