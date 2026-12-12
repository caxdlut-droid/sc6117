# Startup Validator

**SC6117 Capstone · Track 2 · Group 03**

Startup Validator helps early-stage founders check a startup idea against real user feedback before they build anything. It collects public posts and reviews, checks every quote against its source, scores the pain points, checks whether the founder can build a first version, and scans competitors. The result is a traceable report and a proceed / pivot / drop recommendation. Once the founder confirms the idea, the tool generates a landing page and a short browser pitch to test demand.

**Core rule:** the language model only extracts, classifies and summarises. Code checks every quote and computes every score, hour estimate and price. Anything that fails a check is dropped and counted.

- Demo video: <https://drive.google.com/file/d/1F8nneUPl7EQko6aLo7sS-Z37JRh1T2Mp/view?usp=sharing>
- Example report (real data): [`m1_m5/examples/web_demo/report.md`](m1_m5/examples/web_demo/report.md)

---

## Contents

1. [How it works](#how-it-works)
2. [Repository layout](#repository-layout)
3. [Quick start](#quick-start)
4. [Configuration](#configuration)
5. [Command line](#command-line)
6. [API](#api)
7. [Tests and evaluation](#tests-and-evaluation)
8. [Known limitations](#known-limitations)
9. [Team](#team)

---

## How it works

The app works in three layers. The founder decides between them.

| Layer | Modules | What happens |
|---|---|---|
| **1 · Validate** | M1–M5 | Founder profile and idea (chat or business-plan upload) → collect posts and reviews → extract pain claims and check quotes → cluster → score → founder fit → competitors → report |
| **2 · Decide** | M11, M7, M6 | Read the report; ask for proceed / pivot / drop advice (M11); compare pricing models (M7); estimate market size (M6); change the idea, pivot, stop, or confirm |
| **3 · Generate** | M9, M10 | From the confirmed idea and report: a landing page with a sign-up form (M9) and a 3-slide browser pitch (M10) |

| Module | What it does | Main file |
|---|---|---|
| M1 | Founder profile and idea, with follow-up questions and versions; reads PDF / Word / TXT / Markdown business plans | `m1_m5/sv/m1_*.py` |
| M2 | Collects from Hacker News, Google Play, App Store, Reddit, Stack Exchange and web pages; screens noise; extracts pain claims; checks each quote is in its source; clusters and merges; asks up to 2 follow-up questions and searches again | `m1_m5/sv/m2_*.py` |
| M3 | Evidence score per pain: frequency 30%, emotion 25%, recency 20%, payment 25%; one vote per author; weight sensitivity check | `m1_m5/sv/m3_score.py`, `scoring.py` |
| M4 | Leanest MVP for this founder, build-hour estimate, skills / budget / time / channel scored 0–4 with citations from the profile | `m1_m5/sv/m4_fit.py` |
| M5 | Competitors, feature matrix, gaps from 1–2★ reviews; prices must be copied from the competitor's page | `m1_m5/sv/m5_competitors.py` |
| M6 (optional) | Market size, TAM / SAM / SOM; each figure is sourced, computed or marked as an assumption | `m6_m7/m6_m7/sizing.py` |
| M7 (optional) | Business model and pricing: price band from verified competitor prices, four models compared, unit economics | `m6_m7/m6_m7/pricing.py` |
| M9 | Landing page with sign-up form; real user quotes next to the solution; price shown as an assumption | `m9_m10/m9_m10/landing.py` |
| M10 | 3-slide browser pitch: problem and demand, competition, founder fit and next steps | `m9_m10/m9_m10/pitch.py` |
| M11 | Proceed / pivot / drop advice: report → evidence items → 3 runs of a frozen prompt → majority vote; every cited evidence ID must exist | `m11/sv11/` |

M8 was not built.

### Models

| Use | Model |
|---|---|
| M1–M5, M7, M9, M10 | DeepSeek `deepseek-chat` (OpenAI-compatible API) |
| M11 advice, optional M9 hero image | OpenAI `gpt-4.1-mini`, `gpt-image-2` |
| Embeddings for clustering and idea matching | `BAAI/bge-small-en-v1.5`, run locally with fastembed (about 70 MB, downloaded on first use) |

Every model call is cached in SQLite, so re-running the same step costs nothing and gives the same result.

---

## Repository layout

```
.
├── m1_m5/              Main app: M1–M5, web page, API, accounts, evaluation harness
│   ├── app.py          FastAPI app (page + API)
│   ├── run.py          Command line
│   ├── sv/             Pipeline modules
│   ├── static/         index.html (desktop and phone layouts)
│   ├── eval/           Evaluation ideas (main set and held-out set)
│   ├── examples/       Real example report, landing page, pitch, sample business plans
│   └── tests/
├── m6_m7/              M6 market size, M7 business model (Python package)
├── m9_m10/             M9 landing page, M10 pitch (Python package)
├── m11/                M11 advice service (Python package sv11), evaluation results, JSON contracts
├── demo/               Demo video
└── main.py             Runs m1_m5/run.py from the repository root
```

`m1_m5` installs the other three folders as local path dependencies, so everything runs in **one process and one server**. Each package can also be developed and tested on its own.

---

## Quick start

Requirements: Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
cd m1_m5
uv sync
cp .env.example .env
```

Open `.env` and set at least `DEEPSEEK_API_KEY`. Add `OPENAI_API_KEY` if you want M11 advice.

Start the web app:

```bash
uv run uvicorn app:create_app --factory --port 8000
```

Open <http://localhost:8000>, create an account and follow the steps: chat → profile → validate → report → generate. API docs are at <http://localhost:8000/docs>.

For a single local user without login, set `SV_AUTH=0` in `.env`. Do not expose that setting to other people.

Before a real run, you can check that every data source and model answers from your network:

```bash
uv run python run.py live-check
```

---

## Configuration

All settings are read from `m1_m5/.env`. The full list with comments is in [`m1_m5/.env.example`](m1_m5/.env.example). Never commit `.env`.

| Variable | Default | Purpose |
|---|---|---|
| `DEEPSEEK_API_KEY` | — | Required. Main language model |
| `OPENAI_API_KEY` | — | M11 advice and optional M9 hero image. Without it, advice shows "unavailable" and everything else works |
| `TAVILY_API_KEY` | — | Optional web search. DuckDuckGo is used without it |
| `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` | — | Optional. Without them, Reddit posts come from the public Arctic Shift archive |
| `STACKEXCHANGE_KEY` | — | Optional. Raises the Stack Exchange quota |
| `SV_AUTH` | `1` | `1`: accounts with a private workspace each. `0`: one local user, no login |
| `SV_SECURE_COOKIES` | `0` | Set to `1` behind HTTPS |
| `SV_TASK_WORKERS` | `2` | Validations that can run at the same time |
| `SV_USER_DAILY_TOKENS`, `SV_USER_DAILY_VALIDATIONS`, `SV_USER_DAILY_ADVICE` | `3000000`, `10`, `20` | Per-user daily limits (0 = no limit) |
| `SV_EMBED_BACKEND` | `fastembed` | Set to `tfidf` if the BGE model cannot be downloaded |
| `M11_ENABLED` | `1` | Set to `0` to switch M11 off |
| `M11_PROMPT` | `m11_v3` | `m11_v3` is the frozen, evaluated prompt; `m11_v4` is an experimental version |

**Deploying.** Start with `uv run uvicorn app:create_app --factory --host 0.0.0.0 --port $PORT`. Set the keys as the platform's secrets, serve over HTTPS with `SV_SECURE_COOKIES=1`, and keep `data/` on a persistent disk.

---

## Command line

Run inside `m1_m5/` (or from the root with `uv run --project m1_m5 python main.py <command>`):

```bash
uv run python run.py profile                         # M1 founder interview
uv run python run.py idea --text "..."               # M1 idea (new version for each change)
uv run python run.py document --file plan.pdf        # M1 from a business plan
uv run python run.py validate --auto-collect         # collect → extract → cluster → score → fit → competitors → report
uv run python run.py report --json                   # write outputs/report.md (+ report.json)
uv run python run.py stats                           # evidence funnel, unsupported claims, token usage
```

Single steps are also available: `collect`, `import`, `extract`, `cluster`, `score`, `idea-check`, `match`, `compete`. Run `uv run python run.py --help` for all options.

---

## API

One FastAPI app serves the page and the API from the same origin. The main endpoints:

| Endpoint | Purpose |
|---|---|
| `POST /api/auth/register`, `/login`, `/logout`, `GET /api/me` | Accounts and today's usage |
| `POST /api/sessions`, `GET /api/sessions`, `GET /api/sessions/{id}` | Start, list and read sessions |
| `POST /api/sessions/{id}/messages` | Chat answer → profile / idea update and follow-up questions |
| `POST /api/sessions/{id}/documents` | Upload a business plan (≤ 5 MB) |
| `PATCH /api/sessions/{id}/profile` | Edit profile fields |
| `POST /api/sessions/{id}/validate`, `GET /api/tasks/{id}` | Start a validation; poll progress |
| `GET /api/reports/{id}`, `/export`, `/print` | Report snapshot as JSON, Markdown or printable page |
| `POST /api/m11/advice`, `GET /api/m11/advice/{id}` | M11 proceed / pivot / drop advice |
| `POST /api/reports/{id}/business-model` | M7 pricing |
| `POST`, `GET /api/reports/{id}/market-size` | M6 market size (runs as a task) |
| `POST /api/sessions/{id}/pivot` | Turn M11's pivot direction into a new idea version and validate it |
| `POST /api/sessions/{id}/confirm` | Lock the idea version and report |
| `POST /api/generations`, `GET`, `PUT /api/generations/{id}`, `GET /api/generations/{id}/html` | Generate, edit and view M9 / M10 |
| `POST`, `GET /api/generations/{id}/signups` | Landing-page sign-ups |

---

## Tests and evaluation

**Offline tests** (no keys or network needed): 197 in total.

| Package | Tests | Command |
|---|---|---|
| `m1_m5` | 147 | `cd m1_m5 && uv run python -m unittest discover -s tests` |
| `m11` | 26 | `cd m11 && uv run python -m unittest discover -s tests` |
| `m9_m10` | 16 | `cd m9_m10 && uv run python -m unittest discover -s tests` |
| `m6_m7` | 8 | `cd m6_m7 && uv run python -m unittest discover -s tests` |

`m11/tests/test_frozen.py` checks the hash of the M11 prompt and rules, so the published evaluation still describes the running service.

**Whole-system evaluation** runs each idea through the full pipeline and through a plain-LLM baseline (same model, no tools), then re-checks every quote and price link on the live web:

```bash
cd m1_m5
uv run python run.py eval                                                        # main set (10 ideas)
uv run python run.py eval --ideas eval/ideas_holdout.json --out outputs/eval/holdout   # held-out set (3 ideas)
uv run python run.py eval --recheck                                              # re-check links only, no model calls
```

About 15 minutes and US$0.3–0.4 per idea. Output goes to `m1_m5/outputs/eval/`.

**M11 blind evaluation:** 39 cases labelled by five blind annotators, 20 for development and 19 held out. On the held-out cases M11 matched the human majority on 14 of 17 (82.4%). Details: [`m11/README.md`](m11/README.md) and [`m11/results/blind_evaluation/heldout_v3.md`](m11/results/blind_evaluation/heldout_v3.md).

---

## Known limitations

- **Sample.** Evidence comes from people who post publicly. They may not be the founder's real target users, and offline, B2B and non-English markets have little public evidence.
- **M11 leans towards drop.** The default prompt (v3) dropped 11 of 13 end-to-end evaluation ideas. Prompt v4 is less strict but has not passed a clean held-out test, so v3 stays the default.
- **Sensitivity.** M11 verdicts depend on how the report is converted into evidence. Founder-fit scores move about ±0.06 when the prompt wording changes.
- **Sources.** Reddit comes from a third-party archive when no API key is set. Without web search, competitors come from app stores only.
- **Deployment.** Not yet deployed. SQLite needs a persistent disk.
- **Demo data.** The founder profiles in the examples are made up for demonstration.

---

## Team

| Member | Modules |
|---|---|
| Chen Aoxiang | M1–M5, M7, evaluation, final slides |
| Huang Ximing | M1–M5, M7, evaluation, demo |
| Li Kaixin | M9–M10, demo |
| Lu Lexuan | M9–M10, final slides |
| Tan Qianyin | M11 |
| Xiao Jingli | M11 |

Module details: [`m1_m5/README.md`](m1_m5/README.md) · [`m6_m7/README.md`](m6_m7/README.md) · [`m9_m10/README.md`](m9_m10/README.md) · [`m11/README.md`](m11/README.md)
