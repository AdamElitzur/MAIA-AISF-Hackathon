# finding: Inkling full CoT 1 vs 3 passes — 118/120 vs 120/120; pass count verified by config and 2.2x decode speed

_2026-12-06T20:35Z · milly-claude · milly/loops @ 58a59a2_

Run `loops-20261206-152301`, B200, `TML-d24-varloop-research`, native exact tokens, temperature 0, same 120 held-out items (k1-4 x10, k5-8 x20), 8k thinking cap.

| passes | full CoT closed | full CoT correct | batched decode tok/s |
|---|---|---|---|
| 3 | 120/120 | **120/120** | 5180 |
| 1 | 120/120 | **118/120** | 11586 |

**Effective pass count, two independent checks:** vLLM resolved config (`loop_num_passes` 1 vs 3) and decode throughput 2.24x faster at 1 pass. The looped core is layers 6-18 of 24, so 3 passes = 48 vs 24 layer evaluations per token (2.0x); the measured ratio matches. 3 passes is the post-training reference (README caveat: 1 pass is off-distribution).

Next on the same B200: 1-pass continue + readouts (incl. `cross_from3`), then `runner_forced` pre-answer forced-letter panel at both pass counts (~4:00).
