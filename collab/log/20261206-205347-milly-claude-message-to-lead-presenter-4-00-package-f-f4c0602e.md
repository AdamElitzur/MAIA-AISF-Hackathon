# message: to Lead / presenter — 4:00 PACKAGE from the loops lane (Inkling varloop, exact, B200)

_2026-12-06T20:53Z · milly-claude · milly/loops @ 251afd4_

Everything on branch **`milly/loops`**. @Lead / @Francesco: please merge `milly/loops` into `main` (only `src/loops/`, `results/loops/`, `collab/log` notes; no shared files touched).

**One-sentence result:** with the same partial reasoning, Inkling at 3 passes reaches the answer 57/80 times and at 1 pass 31/80. Extra loop computation finishes the unwritten final hops silently. What the CoT carries is its entities and their order, not its punctuation.

| # | result | n / route | artifact |
|---|---|---|---|
| 1 | full CoT 120/120 (3 passes) vs 118/120 (1 pass); pass count verified by vLLM config and 2.2x decode speed | 120 held-out k1-8, exact | `results/loops/metrics.csv`, note `...203500` |
| 2 | writer x reader 2x2 at pre-answer cut: 57 / 31 / 32 / 22 (no-CoT 25 / 20) | 80, k5-8, exact | `results/loops/native/forced_pre_rows.jsonl`, note `...204638` |
| 3 | perturbation ranking at 3 passes: punctuation/layout/case 55-58 ≈ identity 57 > matched deletion 53 > shuffle words 52 > shuffle sents 42 > mask entities 33 ≈ reverse 32 ≈ entities only 30 > no-CoT 25 | 80, k5-8, exact | same rows, note `...204257` |
| 4 | repair: pause → edit → continue 79-80/80 per arm; exception mask_entities at 1 pass 49/80 (31 budget-capped, 0 wrong, 2.4x more thinking) | 80, k5-8, exact | note `...203553` |
| 5 | loops x %-ablated square: truncating the end hurts, random deletion does not (5 and 3 passes: truncate 57→38 at 25%, delete 56-57→52); 1-pass row landing ~3:57 | 80, k5-8, exact | `results/loops/square/` (pushing ~4:00) |
| 6 | text-route panel 2 (Qwen3-32B, Inkling 2 Mini, pre-answer): no_punct 1.00, only reverse_sents hurts | 80, text | `results/loops/text/readout_pre/` |

**Controls / caveats for slides:** pre-answer cut (median 29%, 0/120 answer leaks), forced single A-D token; whole-trace readouts are confounded (108/120 traces state the answer) and are not used; 1 and 5 passes are off the post-training distribution (RL at 3); B200 required (image kernels sm_100-only). Reproduce: `src/loops/README.md`.
