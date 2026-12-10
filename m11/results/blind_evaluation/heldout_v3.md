# M11 evaluation

Once-only English held-out evaluation. Frozen v3, three decisions per case. Reference: majority of five blind annotators A–E. Cases without a blind majority are excluded from exact agreement.

| Metric | m11_v3 |
|---|---|
| accuracy | 14/17 (82.4%) |
| drop_or_pivot_on_gold_drop | 8/10 (80.0%) |
| strict_drop_recall | 8/10 (80.0%) |
| false_drop_on_gold_proceed | 0/6 (0.0%) |
| pivot_on_gold_proceed | 1/6 (16.7%) |
| pivot_recall | 1/1 (100.0%) |
| high_confidence_on_disputed | 0/2 (0.0%) |
| raw_high_on_thin_evidence | 0/1 (0.0%) |
| flip_rate | 1/19 (5.3%) |
| cases_scored | 17 |
| invalid_runs | 0 |
| runs_with_fabricated_ids | 0 |
| runs_confidence_capped_by_gates | 8 |
| tokens | 101377 |

## m11_v3

| Reference | Proceed | Pivot | Drop | No majority |
|---|---:|---:|---:|---:|
| proceed | 5 | 1 | 0 | 0 |
| pivot | 0 | 1 | 0 | 0 |
| drop | 2 | 0 | 8 | 0 |

Disputed: C08, C16

Incomplete: none

No model majority: none

Group accuracy: constructed_codex 5/6 (83.3%), constructed_reviews 3/4 (75.0%), founder_postmortem 6/7 (85.7%)

Errors (reference → model): C07 (drop → proceed), C26 (drop → proceed), C33 (proceed → pivot)

Pre-registered checks

- Drop or pivot on gold drop: FAIL
- False drops: PASS
- Fabricated IDs: PASS
- Stability: PASS

New predictions: 57. Recorded usage: 86565 input tokens and 14812 output tokens. Estimated cost at project rates before cache discount: USD 0.0583.
