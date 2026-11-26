"""M2 data collection. Official APIs / documented endpoints only:
Reddit (PRAW), Hacker News (Algolia API), Google Play reviews.
Respect each platform's terms; keep volumes small and cache everything."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

from .config import Settings
from .core.textutil import hash_author, sha256_hex
from .db import Database

log = logging.getLogger(__name__)
MIN_CHARS = 40


@dataclass
class RawPost:
    item_id: str
    platform: str
    source_url: str
    text: str
    post_date: str | None
    author_id: str
    rating: int | None = None
    query: str = ""


def collect_hn(s: Settings, queries: list[str], per_query: int = 50) -> list[RawPost]:
    out = []
    for q in queries:
        r = requests.get("https://hn.algolia.com/api/v1/search",
                         params={"query": q, "tags": "(story,comment)", "hitsPerPage": per_query},
                         timeout=20)
        r.raise_for_status()
        for h in r.json().get("hits", []):
            raw = h.get("comment_text") or h.get("story_text") or h.get("title") or ""
            text = BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
            if len(text) < MIN_CHARS:
                continue
            oid = h["objectID"]
            out.append(RawPost(f"hn_{oid}", "hackernews",
                               f"https://news.ycombinator.com/item?id={oid}", text,
                               h.get("created_at"), hash_author(h.get("author"), s.author_salt),
                               None, q))
    return out


def collect_reddit(s: Settings, queries: list[str], subreddits: list[str],
                   per_query: int = 50) -> list[RawPost]:
    import praw
    if not (s.reddit_client_id and s.reddit_client_secret):
        raise RuntimeError("Reddit credentials missing (REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET)")
    reddit = praw.Reddit(client_id=s.reddit_client_id, client_secret=s.reddit_client_secret,
                         user_agent=s.reddit_user_agent)
    out = []
    for sub in subreddits:
        for q in queries:
            try:
                for p in reddit.subreddit(sub).search(q, sort="relevance", time_filter="year",
                                                      limit=per_query):
                    text = f"{p.title}\n{p.selftext or ''}".strip()
                    if len(text) < MIN_CHARS:
                        continue
                    date = datetime.fromtimestamp(p.created_utc, tz=timezone.utc).isoformat()
                    out.append(RawPost(f"reddit_{p.id}", "reddit",
                                       f"https://www.reddit.com{p.permalink}", text, date,
                                       hash_author(str(p.author) if p.author else None, s.author_salt),
                                       None, f"r/{sub}: {q}"))
            except Exception as e:  # private / banned subreddit etc.
                log.warning("reddit r/%s '%s' failed: %s", sub, q, e)
    return out


def collect_play(s: Settings, app_ids: list[str], per_score: int = 100,
                 scores: tuple[int, ...] = (1, 2, 3)) -> list[RawPost]:
    from google_play_scraper import Sort, reviews
    out = []
    for app_id in app_ids:
        for sc in scores:
            try:
                res, _ = reviews(app_id, lang="en", country="sg", sort=Sort.NEWEST,
                                 count=per_score, filter_score_with=sc)
            except Exception as e:
                log.warning("play %s score %s failed: %s", app_id, sc, e)
                continue
            for r in res:
                text = (r.get("content") or "").strip()
                if len(text) < MIN_CHARS:
                    continue
                at = r.get("at")
                out.append(RawPost(f"play_{r['reviewId']}", "playstore",
                                   f"https://play.google.com/store/apps/details?id={app_id}"
                                   f"&reviewId={r['reviewId']}", text,
                                   at.replace(tzinfo=timezone.utc).isoformat() if at else None,
                                   hash_author(r.get("userName"), s.author_salt),
                                   r.get("score"), f"app:{app_id}"))
    return out


def save_posts(db: Database, posts: list[RawPost]) -> int:
    now, n = datetime.now(timezone.utc).isoformat(), 0
    for p in posts:
        cur = db.execute(
            "INSERT OR IGNORE INTO raw_posts(item_id, platform, source_url, text, text_hash, "
            "post_date, author_id, rating, query, fetched_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (p.item_id, p.platform, p.source_url, p.text, sha256_hex(p.text), p.post_date,
             p.author_id, p.rating, p.query, now))
        n += cur.rowcount
    return n
