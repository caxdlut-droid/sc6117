"""M2 data collection: pull posts by domain keywords from official APIs / documented
endpoints, plus import of manually sampled or offline datasets.

  Reddit            official API via PRAW (needs a script app); without a key the public
                    Arctic Shift archive of Reddit posts and comments (no key)
  Hacker News       Algolia API (no key)
  Google Play       1-3 star reviews (google-play-scraper)
  Apple App Store   1-3 star reviews from the public customer-reviews RSS feed (no key)
  Product Hunt      GraphQL API v2 comments (needs a developer token)
  File import       G2 / Trustpilot manual samples (CSV/JSONL), Amazon Reviews 2023, Yelp Open Dataset

source_url, platform, date and author hash are written by code from the source metadata,
never by the LLM. Respect each platform's terms; keep volumes small."""
from __future__ import annotations

import csv
import json
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from .config import Settings
from .db import Database
from .textutil import hash_author, iso_date, sha256_tag

log = logging.getLogger(__name__)
MIN_CHARS = 40
HTTP_TIMEOUT = 20


@dataclass
class RawPost:
    item_id: str
    platform: str
    source_url: str
    post_text: str
    post_date: str | None
    author_id_hash: str
    rating: int | None = None
    query: str = ""


FAILURES: list[dict] = []   # filled by collectors; written to collect_log by record_run()


def _fail(source: str, target: str, err) -> None:
    log.warning("%s %s failed: %s", source, target, err)
    FAILURES.append({"source": source, "target": target, "error": str(err)[:300]})


def record_run(db: Database, source: str, target: str, n_posts: int, error: str = "") -> None:
    """One row per source call, so the report can show which sources failed (coverage gap)."""
    db.execute("INSERT INTO collect_log(run_at, source, target, n_posts, error) VALUES (?,?,?,?,?)",
               (datetime.now(timezone.utc).isoformat(), source, target, n_posts, error[:300]))


def _html_to_text(raw: str) -> str:
    return BeautifulSoup(raw or "", "html.parser").get_text(" ", strip=True)


# ---------------------------------------------------------------- Hacker News
def collect_hn(s: Settings, queries: list[str], per_query: int = 50) -> list[RawPost]:
    out = []
    for q in queries:
        try:
            r = requests.get("https://hn.algolia.com/api/v1/search",
                             params={"query": q, "tags": "(story,comment)", "hitsPerPage": per_query},
                             timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            hits = r.json().get("hits", [])
        except Exception as e:  # noqa: BLE001
            _fail("hackernews", q, e)
            continue
        for h in hits:
            text = _html_to_text(h.get("comment_text") or h.get("story_text") or h.get("title") or "")
            if len(text) < MIN_CHARS:
                continue
            oid = h["objectID"]
            out.append(RawPost(f"hn_{oid}", "hackernews", f"https://news.ycombinator.com/item?id={oid}",
                               text, iso_date(h.get("created_at")),
                               hash_author(h.get("author"), s.author_salt), None, q))
    return out


# ---------------------------------------------------------------- Reddit
def reddit_mode(s: Settings) -> str:
    """"api" with a Reddit key, "archive" when the Arctic Shift archive is on, "" otherwise."""
    if s.reddit_client_id and s.reddit_client_secret:
        return "api"
    return "archive" if s.reddit_archive else ""


def collect_reddit(s: Settings, queries: list[str], subreddits: list[str],
                   per_query: int = 50) -> list[RawPost]:
    if not (s.reddit_client_id and s.reddit_client_secret):
        if s.reddit_archive:
            return collect_reddit_archive(s, queries, subreddits, per_query)
        raise RuntimeError("Reddit credentials missing (REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET)")
    import praw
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
                    out.append(RawPost(
                        f"reddit_{p.name}", "reddit", f"https://www.reddit.com{p.permalink}", text,
                        datetime.fromtimestamp(p.created_utc, tz=timezone.utc).isoformat(),
                        hash_author(str(p.author) if p.author else None, s.author_salt),
                        None, f"r/{sub}: {q}"))
            except Exception as e:  # private / banned subreddit, rate limit ...
                _fail("reddit", f"r/{sub}: {q}", e)
    return out


_GONE = {"", "[deleted]", "[removed]"}
PULLPUSH_URL = "https://api.pullpush.io"
# (Arctic Shift path, its text parameter, PullPush path) per kind: t3 = post, t1 = comment
_ARCHIVE = {"t3": ("/api/posts/search", "query", "/reddit/search/submission/"),
            "t1": ("/api/comments/search", "body", "/reddit/search/comment/")}


def _json_get(url: str, params: dict, ua: str, timeout: float = 60) -> tuple[int, dict]:
    r = requests.get(url, params=params, headers={"User-Agent": ua}, timeout=timeout)
    try:
        body = r.json()
    except ValueError:
        body = {}
    return r.status_code, body if isinstance(body, dict) else {"data": body}


ARCHIVE_PAUSE_S = 600        # an archive that answered 429 is not asked again for this long
ARCHIVE_STOP_AFTER = 3       # consecutive failed searches before the rest of a batch is skipped
_ARCHIVE_PAUSED: dict[str, float] = {}   # archive -> time until which it is left alone


class ArchiveRateLimited(RuntimeError):
    """Both archives answered 429 (or are paused after one): asking again only adds load."""


def _paused(name: str) -> bool:
    return _ARCHIVE_PAUSED.get(name, 0) > time.time()


def _archive_get(s: Settings, kind: str, sub: str, q: str, n: int, after: int) -> tuple[list[dict], str]:
    """Rows from Arctic Shift; when it is busy ("Timeout. Maybe slow down a bit", HTTP 422/5xx)
    after one retry, from PullPush instead. An archive that answers 429 (too many requests) is
    paused for ARCHIVE_PAUSE_S and not retried. Returns (rows, archive used); raises when both
    fail, ArchiveRateLimited when both are paused."""
    path, field, pp_path = _ARCHIVE[kind]
    errors = []
    for attempt in range(2):
        if _paused("arctic-shift"):
            errors.append("Arctic Shift paused after 429")
            break
        try:
            code, body = _json_get(s.reddit_archive_url.rstrip("/") + path,
                                   {"subreddit": sub, field: q, "after": after, "limit": n}, s.reddit_user_agent)
        except requests.RequestException as e:
            code, body = 0, {"error": f"{type(e).__name__}"}
        if code == 200 and not body.get("error"):
            return body.get("data") or [], "arctic-shift"
        errors.append(f"Arctic Shift {code}: {body.get('error') or 'no answer'}")
        if code == 429:
            _ARCHIVE_PAUSED["arctic-shift"] = time.time() + ARCHIVE_PAUSE_S
            break
        if attempt == 0:
            time.sleep(5)
    if _paused("pullpush"):
        errors.append("PullPush paused after 429")
    else:
        try:
            code, body = _json_get(PULLPUSH_URL + pp_path, {"subreddit": sub, "q": q, "after": after, "size": n},
                                   s.reddit_user_agent)
        except requests.RequestException as e:
            code, body = 0, {"error": type(e).__name__}
        if code == 200 and not body.get("error"):
            return body.get("data") or [], "pullpush"
        errors.append(f"PullPush {code}: {body.get('error') or 'no answer'}")
        if code == 429:
            _ARCHIVE_PAUSED["pullpush"] = time.time() + ARCHIVE_PAUSE_S
    if _paused("arctic-shift") and _paused("pullpush"):
        raise ArchiveRateLimited("; ".join(errors))
    raise RuntimeError("; ".join(errors))


def _archive_row(kind: str, p: dict, sub: str) -> tuple[str, str] | None:
    """(text, reddit.com link) of one archive record, or None when deleted / too short."""
    pid = str(p.get("id") or "")
    if kind == "t3":
        body = "" if (p.get("selftext") or "") in _GONE else p["selftext"]
        text = f"{p.get('title') or ''}\n{body}".strip()
        link = p.get("permalink") or f"/r/{sub}/comments/{pid}/"
    else:
        text = "" if (p.get("body") or "") in _GONE else p["body"].strip()
        post_id = str(p.get("link_id") or "").removeprefix("t3_")
        link = p.get("permalink") or (f"/r/{sub}/comments/{post_id}/_/{pid}/" if post_id else "")
    if not pid or len(text) < MIN_CHARS or not link:
        return None
    return text, link if link.startswith("http") else f"https://www.reddit.com{link}"


def collect_reddit_archive(s: Settings, queries: list[str], subreddits: list[str],
                           per_query: int = 25, delay: float = 1.0) -> list[RawPost]:
    """Reddit posts (title + body) and comments matching each query in each subreddit, from public
    archives without a key: Arctic Shift (arctic-shift.photon-reddit.com), falling back to PullPush
    (api.pullpush.io) when Arctic Shift is busy. Posts for every subreddit and query come first,
    then comments, and nothing new is asked once s.reddit_archive_budget seconds have passed
    (archive searches take 5-30 s each). Item ids are the same as with the official API
    (reddit_t3_<id> / reddit_t1_<id>), so both never count twice; links point to reddit.com."""
    after = int(time.time() - s.reddit_archive_years * 365 * 86400)
    start, out, seen, failed_in_row = time.time(), [], set(), 0
    pairs = [(kind, sub, q) for kind in ("t3", "t1") for sub in subreddits for q in queries]
    for i, (kind, sub, q) in enumerate(pairs):
        what = f"r/{sub}: {q} (archive {'posts' if kind == 't3' else 'comments'})"
        if i and time.time() - start > s.reddit_archive_budget:
            _fail("reddit", what, f"skipped: Reddit archive time budget of {s.reddit_archive_budget:g} s used "
                                  f"({len(pairs) - i} of {len(pairs)} searches not run)")
            break
        if i:
            time.sleep(delay)
        try:
            rows, used = _archive_get(s, kind, sub, q, max(1, min(100, per_query)), after)
        except ArchiveRateLimited as e:
            _fail("reddit", what, f"stopped: both Reddit archives answered 429 ({e}); "
                                  f"{len(pairs) - i - 1} of {len(pairs)} searches not run")
            break
        except Exception as e:  # noqa: BLE001  (both archives down, unknown subreddit, bad answer)
            _fail("reddit", what, e)
            failed_in_row += 1
            if failed_in_row >= ARCHIVE_STOP_AFTER:
                _fail("reddit", what, f"stopped: {failed_in_row} archive searches failed in a row; "
                                      f"{len(pairs) - i - 1} of {len(pairs)} searches not run")
                break
            continue
        failed_in_row = 0
        for p in rows:
            row = _archive_row(kind, p, sub)
            key = f"{kind}_{p.get('id')}"
            if row is None or key in seen:
                continue
            seen.add(key)
            author = p.get("author")
            out.append(RawPost(
                f"reddit_{key}", "reddit", row[1], row[0], iso_date(p.get("created_utc")),
                hash_author(None if author in _GONE or author is None else str(author), s.author_salt),
                None, f"r/{sub}: {q} ({used})"))
    return out


# ---------------------------------------------------------------- Google Play
def collect_play(s: Settings, app_ids: list[str], per_score: int = 100,
                 scores: tuple[int, ...] = (1, 2, 3), country: str = "sg") -> list[RawPost]:
    from google_play_scraper import Sort, reviews
    out = []
    for app_id in app_ids:
        for sc in scores:
            try:
                res, _ = reviews(app_id, lang="en", country=country, sort=Sort.NEWEST,
                                 count=per_score, filter_score_with=sc)
            except Exception as e:
                _fail("googleplay", f"{app_id} ({sc} star)", e)
                continue
            for r in res:
                text = (r.get("content") or "").strip()
                if len(text) < MIN_CHARS:
                    continue
                out.append(RawPost(
                    f"play_{r['reviewId']}", "googleplay",
                    f"https://play.google.com/store/apps/details?id={app_id}&reviewId={r['reviewId']}",
                    text, iso_date(r.get("at")), hash_author(r.get("userName"), s.author_salt),
                    r.get("score"), f"app:{app_id}"))
    return out


# ---------------------------------------------------------------- Apple App Store
APPLE_HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
                               "(KHTML, like Gecko) Version/17.0 Safari/605.1.15", "Accept": "application/json"}


def collect_apple(s: Settings, app_ids: list[str], country: str = "sg", pages: int = 3,
                  max_rating: int = 3) -> list[RawPost]:
    """Public RSS feed, newest first, up to 10 pages of 50 reviews per app."""
    out = []
    for app_id in app_ids:
        for page in range(1, pages + 1):
            url = (f"https://itunes.apple.com/{country}/rss/customerreviews/page={page}/"
                   f"id={app_id}/sortby=mostrecent/json")
            entries, err = None, None
            for attempt in range(2):          # Apple's feed sometimes answers empty or 403 once: retry
                try:
                    r = requests.get(url, timeout=HTTP_TIMEOUT, headers=APPLE_HEADERS)
                    r.raise_for_status()
                    entries = r.json().get("feed", {}).get("entry", [])
                    if entries or page > 1:
                        break
                    err = "the feed answered with no reviews"
                except Exception as e:  # noqa: BLE001
                    err = e
                time.sleep(2)
            if not entries:
                if page == 1 and err:
                    _fail("appstore", f"{app_id} page {page}", err)
                break
            if isinstance(entries, dict):
                entries = [entries]
            if not entries:
                break
            for e in entries:
                if "im:rating" not in e:      # app metadata entry, not a review
                    continue
                rating = int(e["im:rating"]["label"])
                if rating > max_rating:
                    continue
                title = e.get("title", {}).get("label", "")
                body = e.get("content", {}).get("label", "")
                text = f"{title}\n{body}".strip()
                if len(text) < MIN_CHARS:
                    continue
                rid = e.get("id", {}).get("label", "")
                out.append(RawPost(
                    f"apple_{rid}", "appstore",
                    f"https://apps.apple.com/{country}/app/id{app_id}?see-all=reviews",
                    text, iso_date(e.get("updated", {}).get("label")),
                    hash_author(e.get("author", {}).get("name", {}).get("label"), s.author_salt),
                    rating, f"app:{app_id}"))
    return out


# ---------------------------------------------------------------- Product Hunt
PH_QUERY = """
query($topic: String!, $first: Int!) {
  posts(topic: $topic, first: $first, order: VOTES) {
    edges { node { id name url
      comments(first: 30) { edges { node { id body createdAt user { username } } } } } }
  }
}"""


def collect_producthunt(s: Settings, topics: list[str], posts_per_topic: int = 10) -> list[RawPost]:
    """Comments on the top posts of a Product Hunt topic (e.g. 'fintech')."""
    if not s.producthunt_token:
        raise RuntimeError("PRODUCTHUNT_TOKEN missing (create one at producthunt.com/v2/oauth/applications)")
    out = []
    for topic in topics:
        try:
            r = requests.post("https://api.producthunt.com/v2/api/graphql",
                              json={"query": PH_QUERY, "variables": {"topic": topic, "first": posts_per_topic}},
                              headers={"Authorization": f"Bearer {s.producthunt_token}"},
                              timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            payload = r.json()
            if payload.get("errors"):
                raise RuntimeError(payload["errors"])
        except Exception as e:
            _fail("producthunt", topic, e)
            continue
        for pe in payload["data"]["posts"]["edges"]:
            post = pe["node"]
            for ce in post["comments"]["edges"]:
                c = ce["node"]
                text = _html_to_text(c.get("body", ""))
                if len(text) < MIN_CHARS:
                    continue
                out.append(RawPost(f"ph_{c['id']}", "producthunt", post["url"], text,
                                   iso_date(c.get("createdAt")),
                                   hash_author((c.get("user") or {}).get("username"), s.author_salt),
                                   None, f"topic:{topic} / {post['name']}"))
    return out


# ---------------------------------------------------------------- File import
def _read_rows(path: Path):
    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8") as fh:
            yield from csv.DictReader(fh)
    else:  # .jsonl / .json lines
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    yield json.loads(line)


def import_file(s: Settings, path: str, fmt: str = "generic", platform: str = "",
                limit: int | None = None, max_rating: int | None = 3) -> list[RawPost]:
    """fmt:
      generic   columns: text, source_url (required); item_id, platform, post_date, author, rating
                (use for G2 / Trustpilot manual sampling: copy text + link + date by hand)
      amazon    Amazon Reviews 2023 JSONL: rating, title, text, user_id, timestamp, asin, parent_asin
      yelp      Yelp Open Dataset review JSON lines: review_id, user_id, business_id, stars, text, date
    Rows rated above max_rating are skipped (complaints live in low ratings)."""
    p, out = Path(path), []
    for n, row in enumerate(_read_rows(p)):
        if limit and len(out) >= limit:
            break
        if fmt == "amazon":
            rating = int(float(row.get("rating") or 0)) or None
            text = f"{row.get('title', '')}\n{row.get('text', '')}".strip()
            asin = row.get("parent_asin") or row.get("asin")
            iid = "amazon_" + sha256_tag(f"{row.get('user_id')}|{asin}|{row.get('timestamp')}")[7:23]
            post = RawPost(iid, "amazon", f"https://www.amazon.com/dp/{asin}", text,
                           iso_date(row.get("timestamp")), hash_author(row.get("user_id"), s.author_salt),
                           rating, f"file:{p.name}")
        elif fmt == "yelp":
            rating = int(float(row.get("stars") or 0)) or None
            post = RawPost(f"yelp_{row['review_id']}", "yelp",
                           f"yelp-open-dataset:review/{row['review_id']}", row.get("text", ""),
                           iso_date(row.get("date")), hash_author(row.get("user_id"), s.author_salt),
                           rating, f"file:{p.name}")
        else:
            if not row.get("text") or not row.get("source_url"):
                log.warning("row %d skipped: needs text and source_url", n)
                continue
            rating = int(float(row["rating"])) if row.get("rating") not in (None, "") else None
            plat = row.get("platform") or platform or "manual"
            iid = row.get("item_id") or f"{plat}_" + sha256_tag(row["source_url"] + row["text"])[7:23]
            post = RawPost(iid, plat, row["source_url"], row["text"].strip(), iso_date(row.get("post_date")),
                           hash_author(row.get("author"), s.author_salt), rating, f"file:{p.name}")
        if max_rating is not None and post.rating is not None and post.rating > max_rating:
            continue
        if len(post.post_text) >= MIN_CHARS:
            out.append(post)
    return out


# ---------------------------------------------------------------- Save
def save_posts(db: Database, posts: list[RawPost]) -> int:
    now, n = datetime.now(timezone.utc).isoformat(), 0
    for p in posts:
        cur = db.execute(
            "INSERT OR IGNORE INTO raw_posts(item_id, platform, source_url, post_text, post_text_hash, "
            "post_date, author_id_hash, rating, query, fetched_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (p.item_id, p.platform, p.source_url, p.post_text, sha256_tag(p.post_text), p.post_date,
             p.author_id_hash, p.rating, p.query, now))
        n += cur.rowcount
    return n
