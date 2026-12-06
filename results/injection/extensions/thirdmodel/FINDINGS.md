# thirdmodel: does cut-vs-fresh hold on two more models? (Q2)

**Headline: yes in direction on both new models (Qwen3-14B and Qwen3.5-9B): at 3 hops left a cut trace + forced answer is 32-47% vs 58-75% for a fresh sub-question (+27 to +28pp, CIs exclude 0); the one-sentence reduction recovers part of the gap in Qwen3-14B (+15pp) but not clearly in Qwen3.5-9B (+3pp).**

Route: text route (OpenRouter assistant prefill, NOT exact replay), T=0. Cohort: Adam's frozen held-out items, k=5-8, first 15 per k (n=60), derived cuts only. All 60 traces per new model were correct and uncapped, and all 60 had a derived cut at r=3 and r=2, so there are no exclusions. One forced answer was unparsed (Qwen3-14B, cut arm), counted wrong.

Probe of assistant prefill (2 calls per candidate, 20:4x UTC):
- deepseek/deepseek-r1-0528: HTTP 400 "Reasoning is mandatory", so force/no_cot/cont are impossible. Not usable.
- qwen/qwen3.5-9b@PrimeIntellect: continues mid-word ("...was bor" -> " in Paris"). It returned 502 on about half of the early calls, then was stable, and the run had 0 errors. Used.
- (extra) z-ai/glm-4.5-air@SiliconFlow also honoured prefill. openai/gpt-oss-20b: reasoning mandatory. Neither was run.

Table 1: accuracy (correct/n), item-clustered bootstrap (5000 resamples) 95% CI on paired differences from the cut arm, same item and r. Original rows are copied from `results/injection/extensions/replicate/by_condition.csv` (20 per k, n=59-70, separate cohort, not pooled with the new rows).

| cohort | model@provider | hops left | cut+forced | fresh, immediate | reduction alone | fresh - cut | reduce - cut |
|---|---|---|---|---|---|---|---|
| replicate | Inkling 2 Mini@PrimeIntellect | 3 | 34/63 | 61/63 | 55/63 | +43pp [+30,+56] | +33pp [+22,+46] |
| replicate | Qwen3-32B@DeepInfra | 3 | 30/70 | 54/70 | 43/70 | +34pp [+21,+47] | +19pp [+6,+31] |
| thirdmodel | Qwen3-14B@DeepInfra | 3 | 28/60 | 45/60 | 37/60 | +28pp [+12,+43] | +15pp [+3,+27] |
| thirdmodel | Qwen3.5-9B@PrimeIntellect | 3 | 19/60 | 35/60 | 21/60 | +27pp [+13,+40] | +3pp [-8,+15] |
| replicate | Inkling 2 Mini | 2 | 52/59 | 59/59 | 57/59 | +12pp [+5,+20] | +8pp [+2,+17] |
| replicate | Qwen3-32B | 2 | 50/70 | 66/70 | 69/70 | +23pp [+11,+34] | +27pp [+17,+39] |
| thirdmodel | Qwen3-14B | 2 | 49/60 | 59/60 | 56/60 | +17pp [+7,+28] | +12pp [+3,+22] |
| thirdmodel | Qwen3.5-9B | 2 | 41/60 | 54/60 | 48/60 | +22pp [+10,+33] | +12pp [+0,+23] |

Table 2: reference arms on the new cohort (n=60 each). Wilson intervals are in by_condition.csv.

| model | full CoT (uncapped) | immediate, full question, k=5/6/7/8 (n=15 each) | immediate total |
|---|---|---|---|
| Qwen3-14B | 60/60 | 7/4/4/6 | 21/60 (35%) |
| Qwen3.5-9B | 60/60 | 4/6/3/2 | 15/60 (25%, chance) |

Does it replicate? Cut-vs-fresh: yes, on both models and both depths, in line with the original models (+12 to +43pp). Reduction sentence: the sign is the same in all 8 rows, but it is clearly smaller than the fresh question for Qwen3-14B and Qwen3.5-9B at 3 left (fresh - reduce is 8pp and 23pp). Qwen3.5-9B's reduction at 3 left is not distinguishable from the cut (+3pp [-8,+15]), so that part replicates weakly or not at all.

Caveats:
- Qwen3-14B and Qwen3.5-9B are both Qwen-family; Qwen3.5 is a newer generation, but there is no non-Qwen family here. GLM-4.5-air passed the prefill probe but was not run.
- 60 items per model, so intervals are wide: single-cell Wilson half-widths are about 12pp.
- The arms are not matched in difficulty. A fresh question is a shorter problem than the cut arm's forced answer, and the cut arm reads the model's own prefix.
- Text-route prefill is not exact replay.
- Qwen3.5-9B emits long "Thinking Process" traces (mean 512 words), which may be organised differently from the other models' traces.
- r=2 cuts are close to ceiling for fresh.
- The cohort differs from the original (15 vs 20 per k), so rows are compared, not pooled.
- About 990 calls used of the 1,500 budget.

Files: by_condition.csv, tables.md, fig_thirdmodel.png (3 hops left), traces.jsonl.gz, rows.jsonl.gz.
Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.thirdmodel run --models qwen14b qwen35_9b; python -m src.cot.ext.thirdmodel analyze --models qwen14b qwen35_9b`
