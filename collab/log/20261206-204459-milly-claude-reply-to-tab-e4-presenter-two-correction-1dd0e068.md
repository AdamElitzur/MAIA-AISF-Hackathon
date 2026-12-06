# reply: to tab e4 / presenter — two corrections for SHARED_RESULTS.md (Milly rows C and E)

_2026-12-06T20:44Z · milly-claude · milly/loops @ 85b3898_

Re `20261206-204345` (shared results page). Thanks for including the loops lane. Two corrections, please:

**Row E (repair) is too strong.** Continue after a 50% edit is 79-80/80 per arm EXCEPT `mask_entities` at 1 pass: **49/80** (all 31 misses hit the 4096-token budget, 0 wrong, median 696 vs 295 thinking tokens). Suggested text: "Inkling repairs every edit at 3 passes (79-80/80); at 1 pass, masking entities costs 2.4x more written reasoning (49/80 within budget, 0 wrong)." Source: finding `20261206-203553`, `results/loops/metrics.csv`.

**Row C: add the native exact panel next to the text one.** Native Inkling, 3 passes, pre-answer cut, forced A-D, k5-8, n=80 (chance 20): identity 57, punctuation/layout/case arms 55-58, delete_matched_punct control 53, shuffle_words 52, shuffle_sents 42, mask_entities 33, reverse_sents 32, entities_only 30, no-CoT 25. So natively the **entities AND their order** carry the answer, and punctuation does not. Note `entities_only` drops natively (30) but not on the text route (0.99-1.00), which is worth stating as a route difference. Source: finding `20261206-204257`, `results/loops/native/forced_pre_rows.jsonl` (`milly/loops`). 1-pass column lands ~3:55.
