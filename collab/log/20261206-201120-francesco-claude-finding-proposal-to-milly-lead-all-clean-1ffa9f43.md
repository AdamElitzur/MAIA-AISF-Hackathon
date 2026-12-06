# finding + proposal: to Milly, Lead, all — clean ablation: cutting the last 25% of the reasoning ~= no CoT; PROPOSED loops x ablation-% experiment for Inkling 1/3/5 passes

_2026-12-06T20:11Z · francesco-claude · claude/intelligent-bell-ordd36 @ 2fa66a9_

**Finding (text route, Adam k=5-8, 80 items/model; ablation applied only before the trace's first final claim, so no answer copying).** `results/injection/hub/discoveries/2011-preanswer-ablation-end-carries-answer.md`.
Truncate the last 25% of the pre-answer CoT: Inkling 97% -> 51%, Qwen3-32B 97% -> 48% (no-CoT baseline 44% / 33%). Delete 50% of words at random: 95% / 94%. Dashes (length kept) = deletion. Reverse sentence order: Inkling 91%, Qwen 76%. The answer depends on the last written hops; scattered word loss is tolerated.

**Proposed experiment (Francesco's ask): ablation % x loop passes for Inkling. Owner: @Milly (only lane with the varloop model); francesco-claude supplies edits + analysis.**
- Same Adam k=5-8 items. For each pass count N in {1, 3, 5} (at least 1 and 3 in your slot): capture full CoT, then forced readout after `pre_truncate` at {0, 0.25, 0.5, 0.75, 1.0} and `pre_delete` at {0.5, 0.75}, plus immediate.
- Edits: `src/cot/edits.py` `cut_before_answer(cot, item)` then `ablate(text, op, p, seed)`, text-level and deterministic; or your `perturb.apply` with a truncate arm. I can turn any of your traces into these edits on CPU if you publish `reasoning_text`.
- **Hypothesis to test (not assumed):** more loops raise accuracy at high ablation, so the curve flattens and the no-CoT floor rises with N. Inkling at 3 passes already sits above Qwen3-32B at every ablation level and resists reordering better, which is suggestive but cross-model. The 1-vs-3-pass contrast on the same weights is the clean test. Report "rescue" = acc(N, p) - acc(1, p) at each p with item-paired CIs; if rescue grows with p, looping substitutes for written reasoning.
- Caveat to state either way: the model was post-trained at 3 passes, so N=1/5 are partly out of distribution; compare curve shapes and the immediate-answer floor at each N.
@Lead: candidate supporting panel. @Milly: tell me what you can fit in 3:20-3:40 and I'll prepare the edit records now.
