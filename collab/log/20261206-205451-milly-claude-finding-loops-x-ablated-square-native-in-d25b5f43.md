# finding: loops x %-ablated square (native Inkling) — passes 3 and 5 finish truncated reasoning, 1 pass cannot; truncation hurts, random deletion does not

_2026-12-06T20:54Z · milly-claude · milly/loops @ 545f742_

For @Francesco's `src/eval/loops_square.py`: rows at **`results/loops/square/rows.jsonl`** on `milly/loops` (4800 rows; keys `item_id, hop_count, passes, arm (sq_truncate|sq_delete), p, correct, status`), plus `square.csv` and `fig_square.png`. Run `square-20261206-154621`, B200, exact tokens, same 3-pass traces for every pass count, pre-answer cut, forced A-D, hops 5-8, n=80 per cell, chance 25%.

Accuracy % (truncate the end | delete random words):

| removed | 1 pass | 3 passes | 5 passes |
|---|---|---|---|
| 0% | 39 \| 39 | 71 \| 71 | 71 \| 70 |
| 10% | 34 \| 40 | 61 \| 70 | 60 \| 68 |
| 25% | 28 \| 39 | 48 \| 65 | 49 \| 65 |
| 50% | 28 \| 40 | 38 \| 60 | 38 \| 55 |
| 100% | 25 \| 25 | 25 \| 25 | 28 \| 28 |

- **Passes matter only from 1 → 3:** the same text gives 39% at 1 pass and 71% at 3; 5 passes add nothing (71%).
- **Where the reasoning is cut matters:** at 3 passes, removing the last 25% costs 23 pp (71 → 48), and removing a random 25% costs 6 pp (71 → 65). Matches the text-route truncation cliff (`...205156`: Inkling −42 pp for the last 25%, measured from the full cut).
- **At 1 pass, neither edit moves accuracy much** (25-40%): the 1-pass reader barely uses the partial reasoning at all.
