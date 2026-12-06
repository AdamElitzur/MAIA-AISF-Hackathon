Status: done (full grid, n=20 per model x k x setting, 8 k, 7 settings, 0 errors).

- Immediate answer (no_cot prompt, reasoning off): Inkling 2 Mini acc k=1..8 = 1.00,1.00,1.00,0.95,0.75,0.55,0.15,0.20; Qwen3-32B = 1.00,1.00,0.95,0.80,0.40,0.20,0.25,0.30 (n=20 each; CIs in rows_summary.csv, e.g. Inkling k=8 [0.05,0.40]).
- Any written reasoning (default, effort minimal/low/medium/high, or visible CoT) gives 1.00 at all k (one miss: Inkling off k=7, 0.95), so accuracy is saturated.
- Reasoning words grow with k: Inkling default 86 (k=1) -> 322 (k=8), about 34/hop; Qwen default 107 -> 398, about 42/hop. Inkling minimal writes 42 -> 183 words and is still 20/20 at k=8.
- Knobs: reasoning.effort changes length for Inkling (mean over k: 125/135/170/217 words for minimal/low/medium/high) but not for Qwen (about 240-250 for all). reasoning.max_tokens is accepted but has no effect on either (pilot n=4).
- Caveat: `off` (reasoning channel disabled, CoT prompt) still writes visible CoT, so it is not a no-CoT baseline; use `immediate`. Inkling immediate pooled k=5..8 is 33/80 here vs 23/30 in main runs (not reconciled).
- Route: OpenRouter text route, providers pinned (PrimeIntellect, DeepInfra), temperature 0, seed 0.
- Command: python -m src.cot.effort_sweep run --settings immediate,off,default,minimal,low,medium,high && python -m src.cot.effort_sweep report
- Files: results/injection/effort_sweep/{SUMMARY.md,rows_summary.csv,fig_effort.png}
