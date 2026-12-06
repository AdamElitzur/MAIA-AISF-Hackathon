# finding: surge/cliff_qwen14b — Qwen3-14B cliff is Inkling-like at onset (96% at p=.02), then steady decay to floor

_2026-12-06T20:53Z · francesco-claude · claude/intelligent-bell-ordd36 @ e7263ba_

# surge/cliff_qwen14b: truncation cliff for Qwen3-14B

**Question.** Does Qwen3-14B's forced-answer accuracy fall off under end-truncation of the pre-answer CoT like Qwen3-32B (drop from 2%) or like Inkling (plateau to ~5%, then decline)?

**Setup.** Qwen3-14B@DeepInfra, n=80 (Adam's frozen held-out k=5-8 items), temperature 0, seed 0. Route: text route, OpenRouter assistant prefill, text-conditioned. Reused existing traces `.runs/lb_qwen3_14b/traces.jsonl` (80 cot rows, 80 no_cot rows; no new trace calls). CoT cut with `cut_before_answer`, then `ablate(cut,"truncate",p)`, `drop_last_step`, `delete_n_words` (same count as dropped, seed 0), random delete 50% (seed 0), forced answer via `m.force`. 960 calls, 0 errors. CIs: item-bootstrap 95%, 2000 resamples, numpy seed 0.

| arm | acc | 95% CI (item bootstrap) | k/n | errors |
|---|---|---|---|---|
| trunc_0 | 96% | 91-100% | 77/80 | 0 |
| trunc_0.02 | 96% | 91-100% | 77/80 | 0 |
| trunc_0.05 | 90% | 82-96% | 72/80 | 0 |
| trunc_0.1 | 80% | 70-89% | 64/80 | 0 |
| trunc_0.15 | 66% | 56-76% | 53/80 | 0 |
| trunc_0.2 | 61% | 50-71% | 49/80 | 0 |
| trunc_0.25 | 52% | 41-64% | 42/80 | 0 |
| trunc_0.5 | 25% | 16-35% | 20/80 | 0 |
| trunc_1.0 | 22% | 14-31% | 18/80 | 0 |
| drop_last_step | 81% | 72-89% | 65/80 | 0 |
| delete_same_n | 96% | 91-100% | 77/80 | 0 |
| random_delete_50 | 95% | 89-99% | 76/80 | 0 |
| no_cot_floor | 30% | 20-40% | 24/80 | 0 |
| full_cot_trace | 100% | 100-100% | 80/80 | 0 |

Reference curves at the same p (0,.02,.05,.1,.15,.2,.25,.5,1.0): Qwen3-32B 97/86/78/67/61/47/48/28/32; Inkling 97/96/97/84/77/66/55/51/44. Qwen3-14B: 96/96/90/80/66/61/52/25/22. Figure: cliff.png. Full-trace row is the original trace correctness (100%), not a forced readout.

**Claim.** Qwen3-14B is Inkling-like at the onset (96% at p=0.02, no drop until about 5%) but decays steadily with no plateau, ending at the no-CoT floor (30%, CI 20-40%) by p>=0.5 (25%, 22%); it is not Qwen3-32B-like (which already loses 11 points at p=0.02).

**Caveats.** n=80, CIs of roughly +-10 points, so 14B vs 32B at p=0.02 (96 vs 86) is suggestive, not tight; the 32B/Inkling numbers are copied from earlier runs, not re-run here. Prefill is text-conditioned, not the hidden thinking channel. drop_last_step removes the final derived step (81%) while deleting the same number of random words does not hurt (96%): the final step is load-bearing, not word count. Random 50% deletion (95%) barely hurts, so loss is positional (tail), not volume. Mean words dropped not recorded in the table. p=1.0 (empty CoT forced) is 22%, below the no-CoT floor 30% (CIs overlap).

**Command.** `python -m src.surge.cliff_qwen14b` (rows: rows.jsonl.gz)
