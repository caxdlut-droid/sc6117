# Startup Validator — M1–M5 + optional M9 (landing page) and M10 (pitch) (Python 3.12)

The LLM extracts, classifies and summarises. **It never creates facts**: every pain point keeps its
source link and a quote that is verified, in code, to exist in the original text.

```
M1 profile ─────────────────────────────┐
public sources → M2 extract/cluster → M3 score → M4 fit → M5 competitors → report.md
                                                      └→ M9 landing page → visits/sign-ups ┐
                                                      └→ M10 one-pager + deck ◄────────────┘
```

## LLM provider (swap without touching module code)
All modules call `LLM.parse(schema, system, user)` / `LLM.embed(texts)` in `sv/llm.py`. Providers are
OpenAI-compatible endpoints listed in `sv/config.py` (`PROVIDERS`); pick one in `.env`:

| `SV_PROVIDER` | key | default models | structured output |
|---|---|---|---|
| `deepseek` (default) | `DEEPSEEK_API_KEY` ([get one](https://platform.deepseek.com/api_keys)) | deepseek-chat; embeddings run locally (`BAAI/bge-small-en-v1.5` via fastembed, no key) | JSON mode |
| `gemini` | `GEMINI_API_KEY` ([get one](https://aistudio.google.com/apikey)) | gemini-2.5-flash / -flash-lite, gemini-embedding-001 | JSON mode + pydantic validation |
| `openai` | `OPENAI_API_KEY` | gpt-4o / gpt-4o-mini, text-embedding-3-small | native `chat.completions.parse` |
| `qwen` | `DASHSCOPE_API_KEY` | qwen-plus / qwen-turbo, text-embedding-v3 | JSON mode |
| `ollama` | – | qwen2.5:7b, nomic-embed-text (local) | JSON mode |

Switching to OpenAI later = `SV_PROVIDER=openai` + `OPENAI_API_KEY=...`. In JSON mode the schema goes into the
prompt, the reply is validated with pydantic and sent back once with the error if invalid. The cache key includes
provider + model, so results from different providers never mix (useful for the "independent reviewer" comparison).
Note: embeddings from different providers are not comparable, so re-run `cluster` after changing the embedding model.

## Setup
```bash
# from the repo root (uv manages Python 3.12 + deps from pyproject.toml)
uv sync
cd startup_validator
cp .env.example .env        # set DEEPSEEK_API_KEY (and Reddit keys if you use Reddit)
uv run python -m unittest discover -s tests -v   # offline tests, no key needed (fake LLM)
# without uv: python3.12 -m venv .venv && pip install -r requirements.txt
```

## Run (suggested order)
```bash
python run.py profile                                   # M1 interview (asks follow-ups if thin)
python run.py collect --domain "student budgeting" \
    --queries "budgeting app" "track expenses" "split bills" \
    --subreddits personalfinance singapore --hn --play com.example.app
python run.py extract --domain "student budgeting"      # M2 screen + extract + verify quotes
python run.py cluster                                   # M2 two-level clustering
python run.py score                                     # M3 annotate + compute scores
python run.py match                                     # M4 fit (add --require-qualified to be strict)
python run.py compete --top 3                           # M5 competitors + gaps
python run.py report                                    # outputs/report.md
python run.py stats                                     # funnel numbers for Evaluation.pdf
# optional modules
python run.py landing --top 1 --baseline                # M9: outputs/landing/<id>/{system,baseline}/index.html
python run.py lp-log C003 --visits 12 --signups 4 --tier "Basic=3" --tier "Pro=1"   # M9 results
python run.py pitch --top 1                             # M10: outputs/pitch/<id>/{deck.html,onepager.md}
```
(Prefix with `uv run` or activate `.venv`. On Windows PowerShell use the same commands.)

## M9 Landing page
- The LLM writes copy against the idea's **fact ledger** (`sv/ledger.py`: M3 metrics, verified quotes, M4 fit,
  M5 competitors/gaps, M9 traction). Each line cites fact ids; `sv/core/claims.py` keeps it only if the ids exist and
  every number in it appears in a cited fact. Problem lines must cite evidence and are shown with the original quote
  and source link. Price tiers are labelled as test options (nothing is charged).
- Form: Netlify Forms by default (drag the `system/` folder onto Netlify), or set `SV_FORM_ACTION` to a
  Formspree endpoint for GitHub Pages. Visitors leave an e-mail **and pick a price tier** (low-cost commitment).
- `--baseline` writes the same page from the pain point alone (no evidence, no checks) for the blind comparison.
- Record results with `lp-log` (or the UI); conversion is stored as a *directional* signal, never "validated".

## M10 Pitch
- One LLM call writes 8 slides (problem, evidence, solution, why us, competition, business model, traction, next
  steps) as atomic claims citing ledger ids. Unsupported claims are dropped; claims without facts are kept only on
  solution / business model / next steps and labelled *hypothesis*. Traction is written by code from logged M9 data.
- A **risks** slide is generated by rules from M3 flags, M5 coverage and M4 gaps, so weaknesses can't be talked away.
- Outputs: `deck.html` (10 slides, arrow keys, per-slide footnotes with links), `onepager.md` (footnotes),
  `ledger.json`, `audit.json` (claims kept / dropped by reason, for the traceability metric in Evaluation).
Everything is cached in `data/sv.db` (LLM outputs and embeddings too), so re-runs are free and demos are reproducible.

## Layout
| File | Module | Notes |
|---|---|---|
| `sv/m1_profile.py` | M1 | LLM extraction + deterministic missing-field checks, max 3 follow-up rounds |
| `sv/m2_collect.py` | M2 | Reddit (PRAW), HN Algolia API, Google Play reviews |
| `sv/m2_extract.py` | M2 | regex prefilter → mini-model screen → extraction → `verify_quote` → clustering (fine + coarse) |
| `sv/m3_score.py`, `sv/core/scoring.py` | M3 | LLM annotates; code computes frequency / emotion / recency / payment, flags, sensitivity |
| `sv/m4_fit.py` | M4 | embedding pre-filter, rubric with profile citations verified in code |
| `sv/m5_competitors.py` | M5 | robots.txt-aware fetch, snapshots, price quotes verified, gaps from 1–2★ reviews, coverage status |
| `sv/m9_landing.py` | M9 | ledger-checked copy → static HTML with e-mail + price-tier form, baseline variant, metrics log |
| `sv/m10_pitch.py` | M10 | ledger-checked deck + one-pager, rule-based risks, footnotes, audit counts |
| `sv/ledger.py` | M9/M10 | builds the per-idea fact ledger from stored results |
| `sv/llm.py`, `sv/config.py` | — | provider abstraction (Gemini / OpenAI / Qwen / DeepSeek / Ollama), cache, retries |
| `sv/core/*` | — | pure functions (no API, no network) covered by `tests/` |

## Built-in guardrails (map to your Evaluation)
- **Quote verification** (`core/textutil.verify_quote`): exact after normalisation, or a ≥95% contiguous match; else the item is dropped. `python run.py stats` shows how many were rejected.
- **Exclusions**: sarcasm, one-off events and pure rants are flagged by the extractor and excluded.
- **One vote per author** in M3; annotation evidence phrases must appear in the quote or the score is downgraded.
- **Flags** `low_evidence`, `single_platform`, `no_payment_signal`, `stale`; `qualifies` is false if any of the first three is set.
- **Sensitivity**: `top_k_inclusion` = share of 1,000 perturbed weight sets in which a cluster stays in the top 5.
- **M4** scores without a verifiable citation from the profile are reset to 0 (anti-flattery).
- **M5** prices must be quoted from the page snapshot; “no competitor found” is reported as a coverage status, never as an open market.

## Tune before trusting results
`sv/config.py` holds `fine_distance` / `coarse_distance` (cosine distance thresholds), score weights, `min_authors`, `min_platforms`, half-life. The defaults are starting points: label ~50 pairs of “same / different problem”, choose the thresholds on one batch and check on another.

## Known limits
- Non-OpenAI providers use JSON mode; very small local models may fail validation more often (check the logs).
- Gemini's free tier is rate-limited; lower `SV_WORKERS` (e.g. 2) if you see 429 errors.
- Local embeddings download a ~130 MB model on first use (Hugging Face). If that is blocked, set
  `HF_ENDPOINT=https://hf-mirror.com` or use `SV_EMBED_PROVIDER=gemini`/`qwen`.
- Reddit needs approved API credentials. Respect each site's terms: M5 reads only pages allowed by robots.txt, one request per second.
- Web search uses the `ddgs` package; swap `web_search()` in `m5_competitors.py` for any search API you prefer.
- Not included: M6–M8, M11 and the evaluation scripts. M10 marks market size as "not estimated".

## Streamlit UI
```bash
streamlit run app.py
```
Pages: **Pipeline** (run every step, funnel counts) · **Founder profile** (M1 interview) · **Pain-point explorer**
(clusters, quotes, source links, rejected items on demand) · **Evidence ranking** (score breakdown, stability under
weight changes) · **Idea cards** (fit, competitors, gaps, evidence, report download) · **Landing & pitch** (M9/M10
generate, download, record sign-ups) · **Evaluation** (traceability and guardrail counts).
To explore the UI without an API key, copy a populated `data/sv.db` from a teammate; pages only read stored data.
