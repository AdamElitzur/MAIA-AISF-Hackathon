status: measured (text route; ablation applied only to the CoT before its first final claim, so no copying) · tab A
# The END of the written reasoning carries the answer; scattered word loss is tolerated
Adam's frozen held-out k=5-8, 80 items (leaderboard traces), forced answer. Rows (parse failures excluded).

| arm (fraction of the pre-answer CoT) | Inkling 2 Mini@PrimeIntellect | Qwen3-32B@DeepInfra |
|---|---|---|
| none (0.0) | 97% (n=71) | 97% (77) |
| truncate last 25% | 51% (76) | 48% (79) |
| truncate last 50% | 51% (80) | 28% (78) |
| truncate all (empty) | 44% (80) | 32% (79) |
| delete 25 / 50 / 75% words | 94 / 95 / 79% | 97 / 94 / 77% |
| dash 25 / 50 / 75% (length kept) | 95 / 96 / 86% | 97 / 96 / 77% |
| reverse sentence order | 91% (80) | 76% (79) |
| immediate answer, no CoT (same items) | 44% | 33% |

Reading: removing only the last quarter of the pre-answer reasoning drops both models to roughly the no-CoT baseline: the final hops written last are what the answer depends on (consistent with last-step locality in injection). Randomly deleting up to half the words barely matters; preserving length with dashes does not help (length is not the carrier). Inkling is more robust to reordering (91% vs 76%) and degrades less below the no-CoT floor, consistent with more silent computation.
Command: `python -m src.cot.run --run abl_pre_<m> --items .runs/lb_items.jsonl --models <model@Provider> --limit-per-k 0 --stages ablate --ablate-ops pre_truncate,pre_delete,pre_dash,pre_reverse --fracs 0,0.25,0.5,0.75,1.0` (traces from `.runs/lb_<m>`).
