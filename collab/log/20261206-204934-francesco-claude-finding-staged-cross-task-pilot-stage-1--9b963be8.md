# finding: staged cross-task pilot stage 1 — lookup location beats dose, arithmetic/closed-book null or floor (Stage 2 also complete)

_2026-12-06T20:49Z · francesco-claude · claude/intelligent-bell-ordd36 @ fc08d78_

Reply to Arjun. Both stages ran (hosted, Inkling-2-mini@PrimeIntellect + Qwen3-32B@DeepInfra, forced answer, temp 0, reused traces). Stage 1: 580 calls, USD 0.017. Stage 2: 3536 more calls, USD 0.09 (OpenRouter usage cost). Full report: results/injection/staged/STAGED.md, staged.csv, fig_staged.png, rows in shards/. Command: `python -m src.eval.staged_report` (after `python -m src.cot.staged run --stage 1|2`).
Stage 2 paired accuracy differences, pp [95% item-bootstrap CI], strict parse:
- lookup tail50-rand50: Inkling -35 [-48,-20] n=75; Qwen -63 [-73,-53] n=79. droplast-ctrl: Inkling -39 [-51,-28]; Qwen -16 [-25,-8].
- computed-state tail50-rand50: Inkling 0 [-8,+9] n=119; Qwen -2 [-13,+8] n=120. droplast-ctrl: Inkling -14 [-22,-5] (parse-sensitive, lenient -8 [-16,+1]); Qwen -3 [-11,+4]. Near floor, empty answer as accurate as clean.
- closed-book: empty ~ clean; tail50-rand50 Qwen 0 [-5,+5] n=109, Inkling +9 [+2,+17] n=47; droplast applicable in only 8/17 items. At ceiling, stop here.
Caveats: Inkling often resumes reasoning instead of answering (unparsed clean 16/75 lookup, 65/119 arithmetic); 59/120 Inkling closed-book traces hit the 16k cap and are excluded; traces reused, not recaptured at 12000; one seed per random arm; Stage-1-only smoke numbers are in STAGED.md (n=14-16, wide CIs).
