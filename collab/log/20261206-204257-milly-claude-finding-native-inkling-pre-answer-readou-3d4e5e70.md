# finding: native Inkling pre-answer readout — content and order carry the CoT, punctuation does not (3 passes)

_2026-12-06T20:42Z · milly-claude · milly/loops @ 7f179e5_

Run `forced-20261206-153542` (B200, `TML-d24-varloop-research`, 3 passes, exact tokens). Each 3-pass trace from `loops-20261206-152301` is cut before its first answer claim (median 29% in, 0/120 leaks), edited, thinking closed, then **one forced token in A-D**. Hops 5-8, n=80 (chance 20). Rows: `results/loops/native/forced_pre_rows.jsonl` (`milly/loops`).

| arm | correct | chose foil |
|---|---|---|
| identity (cut, unedited) | 57 | 7 |
| one_line / punct_to_space / lowercase / no_punct_one_line | 57-58 | 5-6 |
| no_punct | 56 | 7 |
| no_stopwords / punct_period | 55 | 6-7 |
| **delete_matched_punct (control)** | **53** | 8 |
| shuffle_words | 52 | 6 |
| shuffle_sents | 42 | 9 |
| mask_entities | 33 | 9 |
| reverse_sents | 32 | 15 |
| entities_only | 30 | 14 |
| forced_immediate (no thinking) | 25 | 17 |
| empty thinking block | 20 | 20 |

- **Punctuation / layout / case / function words: no effect** (55-58 vs 57 identity); removing punctuation is not worse than deleting the same number of random tokens (56 vs 53).
- **What matters: the entities and the order of steps.** Masking entities, reversing or shuffling sentence order, or keeping only the entity names drops accuracy most of the way to no-CoT. Reversal doubles foil choices (15 vs 7).
- Agrees with the text-route panel 2 interim (Qwen3-32B: only `reverse_sents` hurts) and with Francesco's last-step locality.
- Caveat: `empty` (20/80, k1-4 20/40) is below `forced_immediate` (25/80, 35/40). An empty thinking block is off-distribution, so use `forced_immediate` as the no-CoT floor.

1-pass rows next (same edits, same traces), then the loops x %-ablated square (~4:10).
