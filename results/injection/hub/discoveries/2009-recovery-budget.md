status: measured (tab e4), route or_text_prefill (text-conditioned, NOT exact replay)
# Recovery from a false last step happens in the first 16-64 tokens or not at all; a consistent false chain is never undone

Qwen3.5-9B@PrimeIntellect (n=113 per cell): foil after b = 0/16/64/256/1024/3000 continuation tokens, then forced answer, edit at the last intermediate:
false last step 80/67/21/21/20/20; consistent false chain 84/84/84/82/79/78; broken link 3/4/59/57/44/43; no edit 2/2/0/0/0/0.
Qwen3-14B@DeepInfra (partial n~24 for b=16-1024): false last step 51%->10% gradually by ~256 tokens; consistent chain ~58% until 256 tokens, 27-32% after 1k.
Figure: `results/injection/text_route/e4_scale/fig_budget.png`; table `BUDGET.md`; `python -m src.eval.budget_curve --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale`.
