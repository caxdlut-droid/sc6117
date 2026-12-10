# Startup Validator — M11 Kill / Pivot advice service (gpt-4.1-mini, Python 3.12)

M11 reads an M1–M5 validation report and advises **proceed** (go on to M9 / M10), **pivot** or **drop**, with a confidence level and the report evidence behind each reason. It is one of three parts of Startup Validator, connected by HTTP:

```
M1–M5 (validation, main page) ──report JSON──▶ M11 (this service) ──advice JSON──▶ M9 / M10
```

The main app forwards `/api/m11/*` to this service, so the browser talks to one address. Formats are fixed in `contracts/`.

Core rule: **the model only judges the evidence it is given; it never adds facts.** Every id it cites must exist in the converted report, or the run is retried once and otherwise discarded.

## Setup
```bash
cd m11
uv sync                       # creates .venv with Python 3.12 from uv.lock
cp .env.example .env          # add OPENAI_API_KEY
uv run python -m unittest discover -s tests -v    # 21 offline tests, no key or network needed
```

## Run
```bash
uv run uvicorn app:create_app --factory --port 8011     # open http://localhost:8011 (API docs: /docs)
uv run python tools/demo_offline.py                     # same page with a fake model: no key, no cost
uv run python tools/real_check.py                       # one real run on the example reports -> results/real_check/
uv run python tools/ablation.py --runs 5                # converter ablation (4 settings) -> results/ablation/
```
The page at `/` is a standalone demo: pick an example report, upload a report JSON or paste one, and ask for advice. It uses the main page's style block unchanged.

| Endpoint | Purpose |
|---|---|
| `POST /api/m11/advice` | body `{"report": <M1–M5 report>, "report_id": "...", "refresh": false}` → advice. The report may be the `report` field of `GET /api/reports/{id}` or that whole response. Same report → same saved advice |
| `GET /api/m11/advice/{advice_id}` | a saved advice |
| `GET /api/m11/health` | status, prompt version, model, runs, whether a key is set |
| `GET /api/m11/usage` | LLM calls, cache hits and tokens |
| `GET /api/m11/examples` | example reports for the demo page |
| `GET /api/m11/static/m11-advice.js` | front-end component for the main page |

Errors: 422 nothing to judge in the report (or an unknown request field), 413 report too large, 502 OpenAI unavailable or no valid run, 503 M11 switched off (`M11_ENABLED=0`).

## How it works
1. **Convert** (`sv11/convert.py`, no LLM). The report becomes a list of evidence items. Ids are the report's own (`C001`, `play_…`), so citations trace back to a quote and link; competitors, competitor-review gaps and report caveats get derived ids (`M5-1`, `C001-G1`, `C001-N1`). Per pain: a summary (authors, sample, platforms, payment breakdown, flags), up to 4 quotes, up to 2 gaps and the report's own caveats; pains that state the idea's problem first, at most 4 pains. M3 payment signals map to evidence types (would pay or already pays → Willingness to pay, workaround → Alternative, switching → Market response). Competitor names are deduplicated. Converter 1.3-1.4: competitors come only from the pains that state the idea's problem (else the top pain), at most 5, direct ones first, and a caveat repeated across pains is kept once; 1.4 also passes the report's complaints about existing products (up to 3 clusters) as "Competitor gap" evidence, which 1.3 left out. With 1.2 every selected pain's scan was merged (15-20 competitors) and M11 chose drop for all 10 ideas of the end-to-end evaluation. Caveats are not dropped entirely: that (converter 1.1) turned a stable drop into a stable proceed on both example reports, so verdicts are sensitive to how counter-evidence is presented. Founder fit (M4) is left out: M11 judges demand and the market.
2. **Judge** (`sv11/advice.py`). The frozen v3 prompt is called `M11_RUNS` times (default 3), exactly as in the development evaluation: strict JSON schema; validation of verdict, confidence, evidence ids and pivot fields (G4–G5) with one retry that lists the problems; confidence gates G1–G3 (thin evidence, payment and no-demand requirements for high confidence). Gates never change the verdict.
3. **Vote.** Invalid runs do not vote. The verdict is the majority; the reasons shown come from the first valid run with that verdict. Service rule (added after the evaluation, not part of the prompt): if the runs disagree, confidence is capped at medium; with no majority, confidence is low.
4. **Save.** Model answers are cached in `data/m11.db` by (model, prompt, input, temperature, run), and each advice is saved with its converted input and per-run results, so re-requests are free and every verdict can be traced.

## Prompt v4 (`M11_PROMPT=m11_v4`)
`sv11/prompts_v4.py` changes the decision structure. v3 decides proceed -> pivot -> drop and stops at the first step that applies, so drop is the fallback. Its development cases were founder post-mortems with traffic and revenue figures, while pipeline reports are pre-launch evidence that almost always lists competitors and rarely a paying segment. In the end-to-end evaluation v3 chose drop for 9 of 10 ideas, including those with strong, corroborated pain. v4 first assesses pain, room and direction, then allows drop only on evidence against the idea, which is the blind-label guide's own definition of drop. A competitor that users complain about counts as room, and thin evidence that is not negative gives proceed with low confidence. The renderer, schema, rules and gates are unchanged; v3 stays frozen and is still the default. v4 is not validated on the blind-labelled development set.

## Prompt v5 (`M11_PROMPT=m11_v5`)
`sv11/prompts_v5.py` keeps v4's structure and makes proceed stricter, because against blind team labels v4 was too optimistic where a free or widely adopted product already does the job (freelance_invoices, flatmate_bills). Room now needs several independent users reporting the same unmet need, and minor complaints about an incumbent do not count. A free or widely adopted incumbent means no room unless an underserved group that pays or works around the gap is in the evidence. Proceed also needs a cost or payment signal, not only complaints. When even the pain rests on one or two people, the answer is drop with low confidence. v5 was written after seeing the team labels for the 13 evaluation ideas, so its scores on them are not independent.

## Out-of-sample check on the development cases (`tools/dev_eval.py`)
v4 and v5 were written after looking at M11's errors on the 13 end-to-end ideas, so those ideas cannot show whether the changes generalise. The check uses the blind-labelled development cases instead, which were not used to write v4 or v5:
- 39 founder cases from the M11 blind-label sheet, rebuilt in English by `eval_dev/build_cases.py` into `eval_dev/cases.json`;
- the reference verdict is the majority of the five blind annotators.

Run it with `uv run python tools/dev_eval.py`. It needs an OpenAI key, costs about $0.5 for three versions and writes `results/dev_eval/summary.md`.

**Decision rule, written before the first run.** The default prompt is chosen on these cases, not on the 13 ideas. A version qualifies only if all three hold:
1. **Not more optimistic than v4.** False proceeds (proceed where the team majority is drop) are no more than v4's. B13 and B25 (Splitwise-type ideas, team majority drop) are not proceed.
2. **No return of the drop bias.** False drops (drop where the team majority has no drop) are no more than v3's.
3. **Better than trivial judges.** Matches with the team majority reach at least those of v3 and of always-drop.

Among qualifying versions, the one with the most matches becomes the default. If none qualifies, v3 stays.

## Frozen parts
`sv11/prompts.py` (prompt v3, case renderer, output schema) and `sv11/rules.py` are copied verbatim from the evaluated package and frozen on 2026-12-02. `tests/test_frozen.py` checks their SHA-256 and the default model settings (gpt-4.1-mini, temperature 0.2, 3 runs). Changing any of them means the development-set scores no longer describe this service.

## M11 blind evaluation

Five blind annotators (A–E) labelled all 39 cases. The team used 20 cases for prompt development and reserved 19 for a final test after freezing v3. The workbook uses Chinese for team annotation. M11 received the case evidence in English. The reference verdict requires at least three matching votes from A–E. The non-blind annotator F is excluded. For each case, the model verdict is the majority of three runs of gpt-4.1-mini at temperature 0.2.

| Case split | Cases | Cases with a human majority | M11 matched the majority |
| --- | ---: | ---: | ---: |
| Development | 20 | 20 | 17/20 (85.0%) |
| Held-out test | 19 | 17 | 14/17 (82.4%) |

All 19 held-out cases were run on 10 December 2026. Two had no human majority and were excluded from the agreement denominator. M11 recommended Drop on 8 of the 10 human Drop cases and Proceed on the other two, below the preset 83% target for flagging human Drop cases as Drop or Pivot. These scores measure M11 judging curated case evidence. The project evaluates the full pipeline separately on startup ideas.

On the development set, strict Drop recall was 10/11, false drops were 1/7, Pivot recall was 1/2, and verdicts varied across runs on 2/20 cases. No run cited a fabricated evidence ID.

[Original blind annotation workbook](results/blind_evaluation/blind_annotations.xlsx) · [Case IDs and split](results/blind_evaluation/case_split.csv) · [Held-out test report](results/blind_evaluation/heldout_v3.md)

## Contracts
`contracts/` holds the JSON Schemas of the request and the response and an example of each. The example response comes from a fake model and shows the format only. `tools/export_contracts.py` regenerates them; `tests/test_contracts.py` fails when the committed files no longer match the code, so a format change must be regenerated and announced to M1–M5 and M9 / M10.

## Connecting to the main page (M1–M5)
See `integration/README.md`: a ten-line proxy for `m1_m5/app.py` and two lines in `static/index.html`.

## Costs
One advice is 3 calls of about 4–5k tokens each (a real report converts to about 40 evidence items). Repeats of the same report are served from the cache.

## Known limits
- v3 was evaluated on hand-curated cases with 1–20 evidence items; converted M1–M5 reports have about 45. A trial on two M1–M5 reports (bill splitting) gave a stable drop on one and drop / pivot / pivot on the other.
- Verdicts depend on how the report is presented: with converter 1.1, which left out the report's repeated caveats, both reports became a stable proceed (`results/real_check_converter_1.1/`). Converter 1.2 keeps every caveat; its real run is in `results/real_check/`. Converter 1.3 narrows competitors to the idea's pain (see above); `run.py eval --m11-only` in m1_m5 compares M11 before/after on the saved evaluation reports.
- A pivot target can restate the original idea (seen once in the trial). This is a known v3 weakness; the prompt is frozen, so it is reported rather than fixed.
- The example reports were rebuilt from the repository's Markdown reports (`sv11/md_report.py`); the service itself receives JSON.
- Plain links inside quotes follow the main page's style, which shows the browser's default link colour in dark mode.
