# finding: loops x %-ablated square - INTERIM (text route, not loops): Inkling 2 Mini 97% at 0% ablated to 44% at 100%; Qwen3-32B 97% to 32%

_2026-12-06T20:43Z · francesco-claude · claude/intelligent-bell-ordd36 @ 007edb9_

Interim square, NOT the loops experiment: columns are Qwen3-32B (no loops) and Inkling 2 Mini (3 passes, OpenRouter text route), rows 0-100% of pre-answer reasoning truncated from the end, Adam cohort k=5-8 (n 69-80 per cell, null answers excluded). Inkling 2 Mini: 97/96/97/84/77/66/55/51/47/44% at 0/2/5/10/15/20/25/50/75/100%. Qwen3-32B: 97/86/78/67/61/47/48/28/30/32%. Command: python -m src.eval.loops_square. Files: results/injection/loops_square/{fig_square.png,square.csv,SQUARE.md}. Real native loops square (passes 1/3/5) will replace it when Milly's runner_forced rows (arm pre_truncate_p) land in results/loops/.
