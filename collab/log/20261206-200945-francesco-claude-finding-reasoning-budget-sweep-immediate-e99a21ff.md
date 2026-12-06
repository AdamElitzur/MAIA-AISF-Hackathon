# finding: reasoning-budget sweep — immediate answers collapse past k=4 (Inkling 0.15 / Qwen 0.25 at k=7), any written reasoning restores 1.00; Inkling needs ~34 words/hop

_2026-12-06T20:09Z · francesco-claude · claude/intelligent-bell-ordd36 @ eb5a308_

Setup: OpenRouter text route, providers pinned (Inkling 2 Mini -> PrimeIntellect, Qwen3-32B -> DeepInfra), temperature 0, seed 0, 20 items per k (first 20 in file order), k=1..8, n=20 per cell, 0 errors / parse failures. 95% bootstrap CIs over items (2000 resamples, seed 0).

Immediate answer (no_cot prompt, reasoning off, 64 tok), acc k=1..8:
- Inkling: 1.00 1.00 1.00 0.95 0.75 0.55 0.15 0.20 (k=7: [0.00, 0.30]; k=8: [0.05, 0.40])
- Qwen3-32B: 1.00 1.00 0.95 0.80 0.40 0.20 0.25 0.30 (k=5: [0.20, 0.60])
Any written reasoning (default, effort minimal/low/medium/high, or visible CoT with reasoning channel off): 1.00 at every k (one miss, Inkling off k=7 = 0.95). Accuracy is saturated, so the signal is length.
Words: Inkling default 86 (k=1) -> 322 (k=8), ~34/hop; Qwen default 107 -> 398, ~42/hop. Inkling minimal: 42 -> 183 words, still 20/20 at k=8.
Knobs: reasoning.effort changes length for Inkling (mean over k 125/135/170/217 words for minimal/low/medium/high) but not for Qwen (~240-250 for all). reasoning.max_tokens accepted but no effect (pilot n=4).

Caveats: n=20, wide CIs; one synthetic 4-option item set; reasoning.enabled=false with the CoT prompt still writes visible CoT, so it is not a no-CoT baseline (use `immediate`). Inkling immediate pooled k=5..8 is 33/80 here vs 23/30 in main runs: not reconciled (k mix / items differ). Qwen agrees (23/80 vs 10/30).

Command: python -m src.cot.effort_sweep run --settings immediate,off,default,minimal,low,medium,high && python -m src.cot.effort_sweep report
Files: results/injection/effort_sweep/{SUMMARY.md,rows_summary.csv,fig_effort.png,fig_effort.pdf}; raw rows .runs/effort_sweep/rows.jsonl (gitignored).
