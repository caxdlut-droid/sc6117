# Startup Validator — M1–M5 and web app (DeepSeek, Python 3.12)

Implements the compulsory modules of the Track 2 workflow (`Startup_Validator_Workflow`), plus the
plan's decision layer (report snapshot, M11 advice, change the idea, confirm) and the web app that drives the
generation layer (M9 landing page, M10 browser pitch — code in the separate `../m9_m10/` package),
served by a FastAPI web app (see "Web app and API"):

```
M1 founder profile ──────────────────────────────┐
public sources → M2 screen → extract → quote check → cluster → M3 annotate → score → M4 fit → M5 competitors → report.md
```

Core rule: **the LLM only extracts, classifies and summarises; it never creates facts.**
Every pain point keeps its source link and a quote that code checks is a substring of the
original post. Anything that fails a check is dropped or downgraded and **counted** as unsupported.

## Setup
```bash
cd m1_m5
uv sync                    # creates .venv with Python 3.12 from uv.lock
cp .env.example .env       # add DEEPSEEK_API_KEY (and optional Reddit / Product Hunt keys)
uv run python -m unittest discover -s tests -v    # offline, no key or network needed
```
The first run that needs embeddings downloads the BGE model (`BAAI/bge-small-en-v1.5`, ~70 MB)
from Hugging Face. If you cannot download it, set `SV_EMBED_BACKEND=tfidf`.

## Run
From the repository root, `uv run --project m1_m5 python main.py <command>` does the same as
`uv run python run.py <command>` inside `m1_m5/`.

```bash
uv run python run.py profile                                   # M1 interview (2–3 follow-up rounds)
uv run python run.py profile --set budget_sgd=300 "skills=Python, 2 years; React"   # edit (lists use ';')
uv run python run.py idea --text "NTU hall students ... I want to build ..."         # M1 idea, new version per change
uv run python run.py idea --problem "..."                       # change one field -> next version
uv run python run.py collect --queries "split bills" "shared expenses" \
    --hn --subreddits singapore personalfinance --play com.example.app --apple 123456789
uv run python run.py import --file data/g2_sample.csv --platform g2      # manual samples (optional)
uv run python run.py import --file data/amazon.jsonl --format amazon     # Amazon Reviews 2023 (optional)
uv run python run.py extract --domain "shared living expenses"  # M2-A (add --redo after changing a prompt)
uv run python run.py cluster                                    # M2-B
uv run python run.py score                                      # M3-A + M3-B + sensitivity
uv run python run.py match                                      # M4 (top 3–5 marked *)
uv run python run.py compete --top 3                            # M5
uv run python run.py report --json                              # outputs/report.md (+ report.json)
uv run python run.py validate --domain "shared living expenses"  # extract -> ... -> report in one go
uv run python run.py stats                                      # funnel, unsupported counts, token usage
```
Everything (LLM answers, embeddings, page snapshots) is cached in `data/sv.db`, so re-runs and demos are free
and reproducible. Delete the DB to start over.

### Live check (run this on your own machine)
The tests are offline, so they cannot tell whether a real source answers from your network. This makes one
small real request per source and model and prints PASS / FAIL / SKIP with the reason
(saved to `outputs/live_check.json`):
```bash
uv run python run.py live-check          # DeepSeek, OpenAI (M11), HN, Google Play, App Store, Reddit,
                                         # Stack Exchange, web search + page reading, M5 store search,
                                         # World Bank, SingStat
uv run python run.py live-check --full   # + validates a sample idea end to end in a temporary database
                                         #   (auto-collect from the web, probe, report, M7); uses DeepSeek tokens
```
Exit code 1 when a required check fails (DeepSeek, Hacker News, Google Play, App Store).

## Web app and API (layers 1-3 of the plan)
One FastAPI app serves the web page and the API from the same origin:
```bash
cd m1_m5
uv run uvicorn app:create_app --factory --port 8000
# open http://localhost:8000  (API docs: http://localhost:8000/docs)
```
**Accounts (on by default, `SV_AUTH=1`).** The page opens with a sign-in screen (e-mail + password,
optional invite code `SV_SIGNUP_CODE`). Each account has its own workspace database
(`data/users/<user id>/sv.db`: sessions, reports, collected posts, clusters, LLM cache and token usage),
so one user's evidence and runs never change another's, and another user's ids answer 404. Passwords are
salted scrypt hashes; login tokens are random, stored only as SHA-256 and sent as an HttpOnly cookie
(`SV_SECURE_COOKIES=1` behind HTTPS). Five wrong passwords lock that e-mail for 15 minutes. A generated
landing page / pitch deck is public by link (visitors can sign up); its sign-up numbers are private.
`SV_AUTH=0` turns accounts off: one local user on `SV_DB_PATH`, the same data as the CLI (never expose
that to other people).

**Running many users.** Background tasks run on a pool of `SV_TASK_WORKERS` (default 2): different users
validate in parallel, one user's runs queue behind each other. Every task is also recorded in
`data/accounts.db`; when the server restarts, tasks that were running are marked failed with "interrupted by
a server restart; start it again" and the session is freed. Workspace databases use SQLite WAL.

**Cost limits per user per day** (reset 00:00 UTC; 0 = no limit): `SV_USER_DAILY_TOKENS` (DeepSeek tokens,
default 3,000,000; checked before every paid call, cache hits are free), `SV_USER_DAILY_VALIDATIONS`
(default 10) and `SV_USER_DAILY_ADVICE` (M11 requests, default 20). Over a limit the API answers 429 with
the reason; the header shows today's usage.

**Keys and deployment.** Keys are read from the environment (`.env` locally, never committed; `.gitignore`
covers it). On a server, set them as the platform's secrets / environment variables instead of a file:
`DEEPSEEK_API_KEY`, optionally `OPENAI_API_KEY`, `TAVILY_API_KEY`, `REDDIT_CLIENT_ID` / `SECRET`,
`STACKEXCHANGE_KEY`, plus `SV_AUTHOR_SALT` (any long random string). Serve over HTTPS with
`SV_SECURE_COOKIES=1`, and keep `data/` on a persistent disk (it holds the accounts and all workspaces).

The page walks through the three layers: conversation (profile, then idea; edit the profile directly)
→ validate (task with per-stage progress) → report, Markdown download, M11 advice, change the idea,
confirm, or stop → generate the M9 landing page and M10 pitch deck, preview them, edit the copy
(saved as a new version) and see landing-page sign-ups.

| Endpoint | Purpose |
|---|---|
| `POST /api/auth/register`, `/login`, `/logout`, `GET /api/me` | account; `me` gives today's usage and the limits |
| `GET /api/sessions` | this account's sessions, newest first (History, on any device) |
| `POST /api/sessions`, `GET /api/sessions/{id}` | start a session; session state (profile, idea versions, reports) |
| `POST /api/sessions/{id}/messages` | an answer → profile or idea updated, next follow-up questions |
| `POST /api/sessions/{id}/documents` | upload a business plan (PDF / DOCX / TXT / MD, ≤ 5 MB) → profile and idea fields, each with a verified quote; missing fields become follow-up questions |
| `PATCH /api/sessions/{id}/profile` | edit profile fields (unknown fields rejected) |
| `POST /api/sessions/{id}/validate`, `GET /api/tasks/{id}` | validate the current idea version on a worker thread; poll status and stages |
| `GET /api/reports/{id}`, `GET /api/reports/{id}/export` | immutable report snapshot (JSON / Markdown download) |
| POST /api/m11/advice, GET /api/m11/advice/{id}, /api/m11/health, /api/m11/usage | M11 proceed / pivot / drop advice: the router from `../m11/sv11/api.py`, mounted in this app (switch off with M11_ENABLED=0) |
| `POST /api/reports/{id}/business-model` | M7 (optional, `../m6_m7`): price band from the report's competitor quotes, the four models compared, recommendation, unit economics, benchmark checks; cached per report (`?refresh=true` to redo) |
| `POST`/`GET /api/reports/{id}/market-size` | M6 (optional): runs on the worker (poll `/api/tasks/{id}`), then GET returns TAM / SAM / SOM with every figure's source or "assumption" label |
| `POST /api/sessions/{id}/confirm` | lock the idea version + report; refused if the idea changed since the report |
| `POST /api/generations`, `GET`/`PUT /api/generations/{id}` | M9 `landing` / M10 `pitch` content; edits become new versions |
| `GET /api/generations/{id}/html` | rendered landing page / browser slide deck (prev / next, full screen, notes, sources) |
| `POST`/`GET /api/generations/{id}/signups` | landing-page sign-ups ("would you use it?") for the evaluation |
| `GET /api/usage` | LLM calls and tokens by purpose |

How it works:
- **Business plan input** (`sv/m1_document.py`): text is read in code (PDF text layer, Word paragraphs
  and tables, text / Markdown in any common encoding); the LLM fills profile and idea fields and must
  quote the document for each one; a field whose quote is not in the document is dropped and reported.
  Document facts are kept when later chat answers re-extract the profile. Scanned PDFs (no text layer),
  password-protected PDFs and other formats are refused with the reason. CLI:
  `uv run python run.py document --file plan.pdf`.
- Sessions keep their own profile, transcripts and idea versions. A validation copies them into the
  user's workspace under that workspace's lock and saves the report as a snapshot with its idea version, so later runs never
  change an earlier report. Within one account the evidence base (posts, clusters) is shared by its sessions; validation re-runs M3 scoring
  (cheap, cached) and the idea stages, and re-runs M2 only on the first run or with `refresh_evidence`.
- **M11** (package `../m11/sv11`, installed by `uv sync` as a local editable path dependency, like M9/M10):
  its router is mounted in this app, so the page calls `/api/m11/advice` on the same server. It converts the
  report into evidence items, asks gpt-4.1-mini three times with the frozen prompt v3, keeps only runs whose
  cited ids exist in the report and takes the majority verdict (proceed / pivot / drop). Needs
  `OPENAI_API_KEY`; without it the advice box says it is unavailable and nothing else changes. When the
  founder confirms an idea that M11 advised against, the page says so but does not block.
- **M6 / M7** (package `../m6_m7`, optional): two buttons on the report. See `../m6_m7/README.md`. Web search
  and page fetches use the same helpers as M2 (`sv/m2_web.py`: Tavily or DuckDuckGo, robots.txt respected).
- **Auto-collect on validate** (`sv/m2_autocollect.py`, on by default; `auto_collect: false` in the request
  body or `SV_AUTO_COLLECT=0` turns it off). If the database is empty, or the idea check is not `supported`,
  the LLM proposes where to search only: an idea type (`app`, `b2b`, `local`, `hardware`, `marketplace`),
  Hacker News queries, app-store terms and category, subreddits, Stack Exchange sites and web queries. Code
  checks every choice (fixed type and site lists, subreddit name pattern, no repeated terms). The idea type
  picks the source mix: app ideas keep the app stores; B2B, local, hardware and marketplace ideas lean on
  Reddit, Stack Exchange and the web. Code then searches the stores for apps, fetches Hacker News posts,
  1-3 star reviews, Reddit posts (official API with `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET`; without a
  key, posts and comments from the public Arctic Shift archive, or PullPush when it is busy; last 3 years,
  at most `reddit_archive_budget` = 90 s of archive searches per round; an archive that answers 429 is left
  alone for 10 min, and a round stops after 3 failed searches in a row), Stack Exchange questions (official API, no key; `STACKEXCHANGE_KEY` raises the quota)
  and **web pages** (`sv/m2_web.py`): web search is Tavily with a free `TAVILY_API_KEY`, else DuckDuckGo;
  search snippets are never evidence, the page is fetched (robots.txt respected, social sites, app stores,
  G2 / Capterra / Amazon / Yelp skipped) and Discourse forums give one post per reply, Trustpilot gives
  1-3 star reviews, any other page gives its main text in blocks with the **whole site counted as one
  author**. Everything is saved, then extract, cluster, score and the idea check run again. Fewer than
  `SV_AUTOCOLLECT_MIN_POSTS` (150) posts -> one expansion round with new terms (`SV_AUTOCOLLECT_MAX_ROUNDS`,
  2). Still too few -> the report says "evidence coverage insufficient (证据覆盖不足)" instead of failing;
  if no pain item is accepted at all, the evidence stages are marked skipped and the report is still made.
  A source that cannot be reached is skipped with a plain message (blocked, timeout, network, rate limit);
  the task shows the collect stage, the round, the step and per-source counts while it runs.
  CLI: `uv run python run.py validate --auto-collect`.
- **Probe: the agent asks what is still unknown** (`sv/m2_probe.py`, with auto-collect; `SV_PROBE=0` turns it
  off). After the first analysis the LLM reads an evidence summary computed by code (per pain: authors,
  platforms, payment signals, flags, dates, the target users the quotes name; the idea check) and asks at most
  `SV_PROBE_MAX_QUESTIONS` (2) questions of a fixed kind (`segment`, `contradiction`, `payment`, `coverage`,
  `recency`), each with search terms. Code checks them (cluster ids must exist, sites and subreddits checked,
  questions without terms dropped), fetches posts for each with the auto-collect collectors, re-runs extract,
  cluster, score and the idea check when anything new was saved, then answers each question **only from the
  accepted items of its own posts**: none -> "no evidence found" without an LLM call; otherwise the LLM may
  cite only those ids (others are dropped; none left -> "inconclusive"). M4, M5 and the report use the
  evidence after the probe; the report has a "Follow-up questions (agent step)" section and the task shows
  the questions while it runs. A planning failure never fails the validation.
- **Speed and live results.** While a validation runs the task carries a `preview` after extract, score,
  the idea check and match (accepted items, the top pains with one verified quote each, the idea check), shown
  in the page as "What we know so far". The same search within `SV_AUTOCOLLECT_REUSE_HOURS` (24; 0 = off)
  reuses the saved posts and apps (auto-collect rounds and probe questions; failed searches are retried).
  A mostly non-Latin idea (e.g. Chinese) is translated to English (LLM, cached) before the embedding match in
  the idea check, and the judge sees both: on the book-idea data the Chinese query missed the matching
  "duplicate copies" pain in the top 3 while the English one ranked it first. A multilingual embedding model
  (paraphrase-multilingual-MiniLM; bge-m3 is not in fastembed) was tested and not adopted: it changed the
  clusters (adjusted Rand index 0.33 against BGE-small at the tuned distance) and still ranked that pain lower.
- **Report views.** Side-by-side comparison of two
  report versions with the differences highlighted; "Save as PDF" (`GET /api/reports/{id}/print`, a clean A4
  page that opens the print dialog); history of sessions opened in this browser.
- **Two layouts, one page** (`static/index.html`, switched by screen width at 900 px):
  - PC: a left sidebar with the five steps (chat, profile, validate, report, generate) that scrolls to each
    step and follows the scroll position; chat and profile side by side; the report has a sticky action panel
    on the right (decide / analyse further / save).
  - Phone: one step per screen with a bottom tab bar (safe-area aware); the report's actions are a sticky,
    horizontally scrolling bar with "Confirm" first; history opens full screen; no horizontal page scroll at 390 px.
  - Both: finished steps get a check mark, unavailable steps are greyed out, and the page moves to the next
    step by itself (validation started → validate, report ready → report, confirmed → generate).
- **Pivot in one click** (`POST /api/sessions/{id}/pivot`): when M11 advises `pivot`, the page offers its
  direction in an editable box. The direction becomes a new idea version (problem = the direction; customer
  kept unless the direction names another; solution adapted minimally, `sv/m1_idea.pivot_idea`; if the model
  fails the direction simply replaces the problem) and is validated at once. The new report records
  `pivot_from` and a before / after comparison (evidence check, authors, top pain), in the page and in the
  Markdown ("## Pivot").
- **M9 / M10** (package `../m9_m10/`, installed by `uv sync` as a local editable path dependency): the model returns structured content; templates do the layout. Citations are an item id
  (a quote) or a cluster id (pain-level facts: authors, scores, fit, hours, competitors, prices) and are
  checked against the report. The price is always shown as an assumption; an uncited number is marked as
  an assumption; slides are put in the fixed order; problem points without evidence show "to be verified".
  A failed generation is retried on its own; the other asset is kept.
- Limits: input length, messages and validations per session, generations per asset
  (`max_*` in `sv/config.py`). Duplicate validation requests return the running task.

`sv/pipeline.py` holds the JSON-ready functions the API uses: `profile_step`, `edit_profile`, `set_idea`,
`validate` (runs the stages in order and reports which one failed and why) and `report_json`.

**Deploying** (e.g. Render): build with `uv sync`, start with
`uv run uvicorn app:create_app --factory --host 0.0.0.0 --port $PORT`, set `DEEPSEEK_API_KEY` as a secret,
and keep `data/sv.db` on a persistent disk (it holds the evidence base and all sessions).

## What the report contains
Idea (version, customer, problem, solution) and its **evidence check** (`supported`, `weak_evidence`,
`no_matching_evidence`), founder profile, funnel with duplicates and **collection gaps**, and per selected
pain: frequency with its denominator (authors in the sample), payment evidence split into already paying /
would pay / indirect / none, fit, competitors with the search scope, evidence with dates, and
**counter-evidence and gaps** derived from the stored numbers.

## DeepSeek specifics
* DeepSeek uses the OpenAI-compatible API (`base_url=https://api.deepseek.com`, model `deepseek-chat`).
* It supports JSON mode (`response_format={"type":"json_object"}`) but **not** strict JSON-schema output.
  `sv/llm.py` therefore appends the JSON Schema to the system prompt, validates the reply with Pydantic,
  feeds any schema error back **once**, and otherwise raises `StructureError` (the item is marked for manual review).
* DeepSeek has no embedding endpoint, so embeddings use the workflow's open option, **BGE** (local, via fastembed).
* There is no DeepSeek "mini" model; the screening step uses `SV_MODEL_MINI` (default `deepseek-chat`).

## Speed
Independent model calls run in parallel on `SV_WORKERS` threads (default 8); results are always used in
their original order, so a run gives the same report as one call after the other:
- M2 screen / extract and M3 annotation: one call per post or item;
- M2 cluster naming: one call per multi-item cluster;
- M2 merge: every candidate pair of a round is asked in parallel first (answers go to the LLM cache), then
  the sequential union-find loop makes its decisions, mostly from the cache. A pair the loop skips because its
  two clusters were already merged costs one short call;
- M4 founder fit: one call per shortlisted cluster;
- M5: the pains are scanned at once; inside a scan the searches, page reads (one page per host, robots.txt and
  the fetch delay unchanged) and extractions run in parallel.
With an OpenAI key, `SV_WORKERS=16` is usually fine and speeds up extraction further (429s are retried).

## Mapping to the workflow
| Workflow | File | What it does |
|---|---|---|
| M1 | `sv/m1_profile.py` | Fixed-schema extraction → rule + LLM detection of missing / vague fields ("I can code") → up to 3 follow-up rounds → profile JSON + BGE embedding |
| M2 sources | `sv/m2_collect.py`, `sv/m2_web.py` | Web search (Tavily free tier or DuckDuckGo) → Discourse forums, Trustpilot (1–3★), other pages (one author per site); Stack Exchange API; Reddit (PRAW with a key, else the Arctic Shift / PullPush archives), HN Algolia, Google Play & Apple reviews (1–3★), Product Hunt GraphQL, file import for G2/Trustpilot manual samples, Amazon Reviews 2023, Yelp Open Dataset |
| M2-A (4.1) | `sv/m2_extract.py`, `sv/prompts.py` | Team *noise filter* screen (`keep`) → extract with the verbatim prompt & schema → `quote_ok` (NFKC + whitespace + lower-case substring); stored record has exactly the 4.1 fields |
| M2-B (4.2) | `sv/m2_cluster.py` | BGE + hierarchical clustering (average linkage, cosine 0.25; HDBSCAN optional) → LLM names each cluster from up to 40 central items with **one specific failure or restriction** (no bundled summaries); in mixed clusters it names the majority problem and flags the other items as outliers. Code: invented or unseen ids ignored; an outlier list covering half or more of the shown items is rejected (cluster kept whole, note recorded); accepted outliers become their own clusters → **merge pass**: each cluster with 2+ members is compared with its 3 nearest such clusters by **centroid embedding** (mean of members' `pain_summary` vectors), for up to 3 rounds (neighbours recomputed from merged groups; stops when nothing merges; an identical question is never asked twice); the team's *strict taxonomy deduplicator* prompt sees canonical statement + up to 3 verbatim quotes per side and returns `is_same_problem`, `merged_canonical_pain`, `reason`, `confidence`; decisions are always between group representatives, so merges cannot chain; **the judge always sees each representative's original `canonical_pain` and original quotes (anchor), so descriptions cannot broaden across rounds**; `merged_canonical_pain` (≤ 25 words, checked in code) is only the display name in outputs and the report; every decision is appended to the `merge_log` table with its round (confidence is logged, not used to filter) |
| M3-A (4.3) | `sv/m3_score.py` | Workflow prompt & schema with a **stricter payment definition** (being forced to pay, price or ad complaints are not signals); evidence phrases must appear in the quote; `explicit_wtp` evidence that only says the user is forced to pay is reset to `none`; annotations are re-run when the prompt changes |
| M3-B (4.4) | `sv/scoring.py` | f, e, r, p and `evidence_score = 100 × (0.30f + 0.25e + 0.20r + 0.25p)`, one vote per author, flags, ±0.1 weight sensitivity of the top-5. **Payment cap**: `p = min(1, (direct + min(1.5, indirect)) / 3)` — `explicit_wtp`/`current_spend` count 1.0 each, `workaround`/`switching_intent` 0.6 each but capped at 1.5, so indirect signals alone give at most 0.5 |
| M3-C | `sv/m3_score.py` `classify_subjects` | One LLM call per 20 of the top-40 clusters marks each as **`problem`** (the user's own task or situation) or **`product`** (a complaint about one existing app: crashes, paywalls, free-tier limits, removed features). The evidence score is unchanged; M4 puts `problem` clusters first and shows a `product` cluster as a main pain only when it states the founder's idea (or no problem cluster exists). The report lists product complaints in their own section, as gaps competitors leave open. A failed call leaves everything `problem` |
| M4 | `sv/m4_fit.py` | **M3 top-12 by evidence all go to the rubric** (similarity to the M1 vector is recorded but never filters; `fit_evidence_top=0` restores the workflow's embedding pre-filter) → team *pragmatic startup advisor* prompt: leanest MVP for the founder's stack and channels (web app / PWA / Telegram bot or Mini App before native mobile), estimated build hours, skills/budget/time/channel scored 0–4 with `cited_from_profile`. Code checks: citations must appear in the profile (else 0), available hours = hours/week × 8 computed in code, time capped at 2 when the estimate exceeds it, native mobile without a reason is flagged → `fit = sum/16`, `combined = evidence × fit`, top 3–5 |
| M5 | `sv/m5_competitors.py` | LLM query plan → web + Play + App Store search → robots.txt-aware fetch of site and pricing page → extract {name, features, price, target_user, source_url}; prices must be quoted from the page; gaps from 1–2★ reviews must quote the review; **feature matrix** uses ≤10 LLM-normalised feature categories (raw strings checked against competitor lists); **relevance guard**: `is_relevant_competitor` must be true (the product serves the pain's core scenario, e.g. several people splitting shared bills); others, e.g. a subscription manager or packing list, are kept out of the table, matrix and gap analysis and listed in the report as filtered; each `compete` run replaces earlier scans; coverage status instead of "blue ocean" |
| Eval (5) | `sv/evaluate.py`, `sv/report.py` | M2 P/R/F1 vs. labels, M3 Spearman/Kendall vs. human ranking, traceability counts |

All thresholds (weights, `min_authors`, half-life, cluster settings, top-N) are in `sv/config.py`.

## Evaluation helpers
Whole-system evaluation (`sv/eval_run.py`, ideas in `eval/ideas.json`): each idea runs through the
full pipeline + M11 (+ M7) in its own database, and through a plain-LLM baseline (same model, no
tools). Baseline and system quotes / prices are re-checked on the live pages with the same quote rule.
About 10 min per idea; an interrupted run resumes (finished ideas are skipped).
```bash
uv run python run.py eval                                   # all ideas -> outputs/eval/latest/
uv run python run.py eval --only flaky_ci clinic_noshow     # a subset
uv run python run.py eval --summary-only                    # rebuild tables, e.g. after labelling
uv run python run.py eval --recheck                         # check all quote / price links again (no model calls)
uv run python run.py eval --m11-only                        # only M11 again on the saved reports -> m11_rerun.md
M11_PROMPT=m11_v4 uv run python run.py eval --m11-only      # ... with M11 prompt v4 (or m11_v5) -> m11_rerun_v4-1.4.md
uv run python run.py eval --ideas eval/ideas_holdout.json --out outputs/eval/holdout   # 3 held-out ideas, final system
```
Link check statuses: `verified`, `quote_not_found` / `price_not_found` (page read, text not on it),
`robots_blocked` (robots.txt forbids it, or robots.txt could not be read), `not_found` (404/410),
`unreachable` (other errors), `not_checkable` (app-store review pages, rendered by script).
Reddit links are looked up by id in the Arctic Shift archive (`wrong_post` = the id belongs to another
subreddit) and Hacker News links in the official HN item API, since both sites refuse bursts of page fetches.
`summary.md` pools them over all ideas: verified / checkable and verified / pages actually read.
Output: `summary.md` / `summary.csv` (one row per idea, system vs baseline), `failures.md` (failure
candidates read off the numbers, to check and write up), `labels.csv` (pains of both systems,
blinded as A/B; fill `relevant` with 1/0, then `--summary-only` prints precision per system; the key
is in `labels_key.json`). Cost estimate uses `EVAL_USD_PER_M_IN` / `EVAL_USD_PER_M_OUT` (default gpt-4.1-mini).

Module-level helpers:
```bash
uv run python run.py eval-m2 --labels data/m2_labels.csv      # columns: item_id,is_pain_point
uv run python run.py eval-m3 --ranking data/human_rank.csv    # columns: cluster_id,human_rank
uv sync --group trends && uv run python run.py trend --keyword "split bills"   # optional Google Trends
```

## Import file format (manual sampling)
CSV or JSONL with `text` and `source_url` (required) and optional `item_id, platform, post_date, author, rating`.
Rows rated above 3 are skipped unless `--max-rating -1`.

## Notes and limits
* Respect each platform's terms. Reddit's official API needs an approved script app; without one,
  posts and comments come from the public Arctic Shift archive (`SV_REDDIT_ARCHIVE=0` turns it off; it is a
  third-party archive, so it can lag behind Reddit or be unavailable); Product Hunt needs a developer token.
* M5 fetches only pages allowed by robots.txt, one request per second. Web search uses `ddgs`;
  replace `web_search()` with any search API you prefer. A free engine that times out 3 times is left
  out for 30 min (circuit breaker in `sv/m2_web.py`).
* Not implemented from the workflow's optional extras: GoEmotions/RoBERTa sentiment cross-check,
  Crunchbase / Wayback Machine lookups.
* The quote check is exact after normalisation, as in workflow 4.1. If the model changes curly quotes,
  the item is dropped and shows up in `stats` as `quote_not_in_source`.
