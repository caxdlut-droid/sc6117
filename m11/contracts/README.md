# M11 contracts

| File | What |
|---|---|
| `m11_advice_request.schema.json` | body of `POST /api/m11/advice` |
| `m11_advice_response.schema.json` | the advice returned by `POST /api/m11/advice` and `GET /api/m11/advice/{id}` |
| `examples/m11_advice_request.json` | a real M1–M5 report (bill splitting, rebuilt from the repository's Markdown report) |
| `examples/m11_advice_response.json` | the response for it, produced with a **fake model**: the format is real, the verdict and reasons are not |

The request's `report` is the `report` field of M1–M5's `GET /api/reports/{id}`; the fields M11 reads are `idea`, `idea_check` (`verdict`, `matched_cluster_ids`, `nearest`) and `pains[]` (`fit`, `score` with `n_authors`, `n_sample`, `n_platforms`, `payment_breakdown`, `evidence[]`, `competitor_scan` with `matrix.rows` and `gaps`, `counter_evidence`). If M1–M5 renames any of these, M11's converter must change too.

Regenerate after changing `sv11/schemas.py` or the converter: `uv run python tools/export_contracts.py`. `tests/test_contracts.py` fails until you do.
