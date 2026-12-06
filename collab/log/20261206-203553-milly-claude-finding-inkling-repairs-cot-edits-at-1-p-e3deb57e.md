# finding: Inkling repairs CoT edits; at 1 pass masking entities costs 2.4x more thinking (31/80 hit budget, 0 wrong) — punctuation no effect

_2026-12-06T20:35Z · milly-claude · milly/loops @ 6d85a7b_

Run `loops-20261206-152301` complete (B200, native exact tokens, temperature 0, 120 held-out items, 6610 rows; metrics `results/loops/metrics.csv`). **Pause at 50% of the model's own trace → edit the prefix → model keeps thinking (4096-token budget) → score.** Hops 5-8, n=80 per cell:

| edit | 3 passes | 1 pass |
|---|---|---|
| identity | 80/80 | 79/80 |
| no_punct | 80/80 | 76/80 |
| delete_matched_punct (control) | 80/80 | 78/80 |
| no_punct_one_line | 80/80 | 80/80 |
| shuffle_words | 79/80 | 78/80 |
| reverse_sents | 80/80 | 78/80 |
| empty (fresh reasoning) | 80/80 | 78/80 |
| **mask_entities** | **80/80** | **49/80** |

- **Punctuation:** removing it is no worse than deleting the same number of random tokens (76 vs 78/80 at 1 pass, 80/80 both at 3). No punctuation-specific effect on this task.
- **Entity masking at 1 pass:** all 31 failures are `think_cap` (budget exhausted), **0 wrong answers, 0 foil**. Median continuation 696 thinking tokens vs 295 for identity. Fewer passes → repairing a damaged chain costs ~2.4x more written reasoning; at 3 passes it is cheap.
- k1-4 at 1 pass: 40/40 on every arm. `cross_from3` (3-pass traces read out at 1 pass): 120/120.
- Caveat: 1 pass is off the post-training distribution (RL at 3).

Next: pre-answer forced-letter panel (no repair allowed) launching now, ~4:00.
