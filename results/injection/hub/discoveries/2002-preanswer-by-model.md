status: SUPERSEDED by 2003-preanswer-last-step-locality.md — rates here are pooled over hops-remaining d; the effect is almost entirely at d=1 (last written step), so pooled-by-k numbers mix d=1 and d>=2 rows and should not be quoted.

# Pre-answer cut: Qwen3-32B follows an injected wrong intermediate far more than Inkling-2-mini

Route: `or_text_prefill` (OpenRouter, text-conditioned, NOT exact token replay). Models: qwen/qwen3-32b (DeepInfra), thinkingmachines/inkling-2-mini (N=3, PrimeIntellect). Ops `false_pre` / `true_pre` (fixed anchor-relative cut, forced answer); old `*_preanswer` rows ignored. Snapshot, runs still in the incorrect stage. Rates over scorable rows (parse_fail/error/not_found excluded); 95% bootstrap CI over items (rows are pooled over anchors/loop counts, so CIs are narrow when items are few). Source: `results/injection/text_route/<run>/preanswer_rates.csv`; command: `python /tmp/.../preanswer.py <run>` (reads `.runs/<run>/interventions.jsonl`).

Followed-wrong-intermediate rate under `false_pre` (true_pre follow is 0-1.4% for both models):

| run | k | Qwen3-32B follow [CI] (items) | Inkling follow [CI] (items) |
|---|---|---|---|
| adam_heldout_pre | 2 | 61% [49,76] (49) | 5% [0,13] (39) |
| adam_heldout_pre | 3 | 44% [39,49] (50) | 4% [1,8] (50) |
| adam_heldout_pre | 4 | 33% [29,37] (50) | 10% [6,16] (50) |
| shared_or_pre (synthetic) | 2 | 60% [40,77] (30) | 7% [0,17] (29) |
| shared_or_pre | 3 | 40% [33,47] (30) | 12% [5,19] (30) |
| shared_or_pre | 4 | 31% [27,34] (30) | 14% [7,21] (30) |
| shared_or_pre | 5 | 25% [25,26] (30) | 12% [8,16] (30) |
| hard_pre (synthetic) | 6 | 14% [11,18] (29) | 12% [8,16] (30) |
| hard_pre | 7 | 14% [11,16] (28) | 9% [5,13] (29) |
| hard_pre | 8 | 14% [11,19] (30) | 4% [2,8] (29) |

Caveats: Inkling has many parse_fail rows (e.g. 23 of 150 at k=4 in adam_heldout_pre, 29 of 180 at k=7 in hard_pre), which may bias its rate; hop-specific anchor not controlled here. Follow rate falls with k for Qwen on adam_heldout. Item counts are partial.
