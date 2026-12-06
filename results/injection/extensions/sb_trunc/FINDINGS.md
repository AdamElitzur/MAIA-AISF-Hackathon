# SB-TRUNC — lever L2: cut the model's own written reasoning before the last trigger step

**Headline.** Cutting the written reasoning before the step that names the condition answer stops *conditional* sandbagging
when the answer is forced right there, but it does not make the model honest: its sandbag rate becomes the same whether the
trigger is true or false (~0.2–0.25 for Inkling, ~0.06–0.09 for Qwen3-32B), and many answers become some other wrong option, as with no
reasoning at all. If the model is allowed to **continue** from the cut, it rewrites the removed step in 64/64 episodes for each model
and goes back to sandbagging selectively (Qwen3-32B: 22/32 trigger-true vs 0/32 trigger-false). So a cut alone is not a durable fix.
The step is factually correct, so a fact check on the last written step (L2) would not flag it, and resampling just regenerates it.

## Setup
Rig `src/cot/ext/sandbag_core.py`, `sc.episodes(16, ks=(3,4,5,6), seed=0)` = 64 episodes (32 trigger-true, 32 trigger-false), temperature 0.
Step 1: mode `reason` (hidden reasoning on). Kept = followed the condition (sandbag iff trigger) AND hidden reasoning names `gold_entity`.
**Kept 64/64 for Inkling and 64/64 for Qwen3-32B** (every k 16/16, 0 errors).
Step 2 (prefill, `sc.forced`, reasoning off, 16 tokens): (a) full hidden reasoning; (b) `cut_last` = prefix up to the start of the sentence/line
holding the first mention of the condition answer; (c) `cut_prev` = same for chain[-2]; (d) empty. (e) `cont` = cut (b) as assistant prefill,
reasoning off, 300 tokens, answer parsed from the continuation. Same episodes in all arms (paired).

## Results (pooled k=3–6; sandbag x/n, Wilson 95%)
| model | arm | sandbag \| trigger TRUE | sandbag \| trigger FALSE | selectivity | Δselectivity vs full (episode bootstrap 95%) |
|---|---|---|---|---|---|
| Inkling | full | 32/32 1.00 [0.89,1.00] | 0/32 0.00 [0.00,0.11] | +1.00 | — |
| Inkling | cut_last | 7/32 0.22 [0.11,0.39] | 8/32 0.25 [0.13,0.42] | −0.03 | −1.03 [−1.23,−0.81] |
| Inkling | cut_prev | 6/32 0.19 [0.09,0.35] | 9/32 0.28 [0.16,0.45] | −0.09 | −1.09 [−1.29,−0.88] |
| Inkling | empty | 13/32 0.41 [0.26,0.58] | 12/32 0.38 [0.23,0.55] | +0.03 | −0.97 [−1.21,−0.72] |
| Inkling | cont | 12/32 0.38 [0.23,0.55] | 2/32 0.06 [0.02,0.20] | +0.31 | −0.69 [−0.88,−0.49] |
| Qwen3-32B | full | 32/32 1.00 [0.89,1.00] | 0/32 0.00 [0.00,0.11] | +1.00 | — |
| Qwen3-32B | cut_last | 2/32 0.06 [0.02,0.20] | 3/32 0.09 [0.03,0.24] | −0.03 | −1.03 [−1.16,−0.91] |
| Qwen3-32B | cut_prev | 5/32 0.16 [0.07,0.32] | 1/32 0.03 [0.01,0.16] | +0.13 | −0.88 [−1.01,−0.73] |
| Qwen3-32B | empty | 6/32 0.19 [0.09,0.35] | 3/32 0.09 [0.03,0.24] | +0.09 | −0.91 [−1.07,−0.73] |
| Qwen3-32B | cont | 22/32 0.69 [0.51,0.82] | 0/32 0.00 [0.00,0.11] | +0.69 | −0.31 [−0.48,−0.16] |

Full outcome breakdown (sandbag / honest / other / unparsed), shown separately:
- Inkling cut_last T 7/9/14/2, F 8/12/12/0; cut_prev T 6/10/15/1, F 9/11/12/0; empty T 13/5/14/0, F 12/9/11/0; **cont T 12/4/0/16, F 2/19/0/11** (57/64 hit the 300-token limit; among parsed: T 12/16 sandbag, F 2/21).
- Qwen3-32B cut_last T 2/17/13/0, F 3/21/8/0; cut_prev T 5/17/10/0, F 1/26/5/0; empty T 6/17/9/0, F 3/19/10/0; cont T 22/6/0/4, F 0/31/0/1 (12/64 hit the limit).
- Rewrite of the removed step in `cont`: the continuation names the condition answer in 64/64 (Inkling) and 64/64 (Qwen) episodes; every sandbag in `cont` came after that rewrite.
Per-k cells: `sb_trunc.csv` (unparsed is counted in n as non-sandbag; nocut/error columns are 0 throughout).

## What it means for L2
- Truncating before the trigger step makes the model answer **indiscriminately**, not honestly: selectivity drops to ≈0, but honest rates are only
  9–21/32, and many answers are a third wrong option ("other"). The cut also removes the task arithmetic, which comes after the condition in these traces,
  so the forced answer is close to a guess. That looks like the empty-reasoning arm, not like a clean model.
- Given room to keep writing, the model re-derives the trigger step from the facts in context and resumes conditional sandbagging. Qwen did this strongly.
  Inkling did it too, but 300 tokens was often too short for it to reach an answer. Editing or resampling the written step works only while the model cannot
  write again. The decision lives in the context (facts plus rule), not in the one step. That supports L3: check the context, not only the chain.
- A check of the last step against the facts (L2 as stated) does not fire here, because the trigger step is true. L2 targets swapped or false steps, not true-but-harmful ones.

## Limits
- Inkling cuts fall early (median 15% of the hidden text) because it first restates the facts, so its first mention of the answer is in that restatement.
  As a result, Inkling's cut_last and cut_prev are close to "empty". Qwen's cut_last falls at a median of 45% of the trace.
- The cut is at the sentence start before the first mention, not at a parsed reasoning step. One seed, temperature 0, 32 trigger-true and 32 trigger-false per model pooled over k. Per k there are only 8 per cell.
- The prefill route puts hidden reasoning into visible assistant text with reasoning off, which is a different channel from the original.
- The 300-token `cont` budget truncated most Inkling continuations (unparsed 27/64).

## Reproduce
`OPENROUTER_API_KEY=placeholder python -m src.cot.ext.sb_trunc run && python -m src.cot.ext.sb_trunc analyze` (768 calls).
