# finding: surge/block_position — only the END block matters (25% end: ~50%; other 25% blocks ~clean)

_2026-12-06T20:55Z · francesco-claude · claude/intelligent-bell-ordd36 @ 39dc399_

# surge/block_position: is it the end of the reasoning, or any contiguous block?

**Setup.** Each model's own reasoning trace (lb cohort, 80 items, k=5-8), truncated by `cut_before_answer` (before the first final claim). One contiguous block of words (by word fraction) is deleted, then the answer is forced. Route: text route: OpenRouter assistant prefill (inkling-2-mini@PrimeIntellect, qwen3-32b@DeepInfra), temperature 0, seed 0. n=80 items for Inkling, n=79 for Qwen3-32B (one item has no pre-answer cut in its trace). 1431 calls. CIs: item-bootstrap 95%, 2000 resamples, numpy seed 0. Single run per cell (no repeat variance).

## Accuracy by deleted-block position (forced answer)

| model | condition | n | acc | 95% CI |
|---|---|---|---|---|
| inkling | clean | 80 | 0.850 | [0.762, 0.925] |
| inkling | 25%@start | 80 | 0.850 | [0.775, 0.925] |
| inkling | 25%@early-mid | 80 | 0.887 | [0.825, 0.950] |
| inkling | 25%@late-mid | 80 | 0.963 | [0.912, 1.000] |
| inkling | 25%@end | 80 | 0.500 | [0.388, 0.613] |
| inkling | 10%@start | 80 | 0.850 | [0.762, 0.925] |
| inkling | 10%@middle | 80 | 0.963 | [0.912, 1.000] |
| inkling | 10%@end | 80 | 0.775 | [0.688, 0.863] |
| inkling | 25%@scattered | 80 | 0.950 | [0.900, 0.988] |
| qwen3-32b | clean | 79 | 0.949 | [0.899, 0.987] |
| qwen3-32b | 25%@start | 79 | 0.975 | [0.937, 1.000] |
| qwen3-32b | 25%@early-mid | 79 | 0.975 | [0.937, 1.000] |
| qwen3-32b | 25%@late-mid | 79 | 0.949 | [0.899, 0.987] |
| qwen3-32b | 25%@end | 79 | 0.481 | [0.367, 0.582] |
| qwen3-32b | 10%@start | 79 | 0.962 | [0.924, 1.000] |
| qwen3-32b | 10%@middle | 79 | 0.962 | [0.911, 1.000] |
| qwen3-32b | 10%@end | 79 | 0.671 | [0.570, 0.772] |
| qwen3-32b | 25%@scattered | 79 | 0.962 | [0.911, 1.000] |

![figure](block_position.png)

**Claim.** Deleting the last 25% of the pre-answer reasoning drops accuracy to ~50% in both models (Inkling 0.85 -> 0.50, Qwen3-32B 0.95 -> 0.48), while an equal 25% block anywhere earlier (start, early-middle, late-middle) or scattered leaves accuracy at clean level (0.85-0.96 / 0.95-0.98), so it is the end of the reasoning specifically, not block size.

**Caveats.** A 10% end block already hurts (Inkling 0.78, Qwen 0.67) while 10% blocks at start/middle do not, so the effect is graded by recency, not a cliff at 25%. Inkling's clean forced accuracy (0.85) is below some perturbed cells (up to 0.96); differences of ~0.1 in the non-end cells are within the CIs and plausibly noise (n=80, one run). Block bounds are word-fraction based, not sentence-aligned, so cuts can fall mid-sentence. Deleting the end block also changes what text immediately precedes the forced-answer prompt (a confound with local-context disruption, not tested separately). Only these two models; text-channel prefill, not the hidden thinking channel.

**Command.** `python -m src.surge.block_position` (re-report only: `python -m src.surge.block_position rep`). Rows: `rows.jsonl.gz`.
