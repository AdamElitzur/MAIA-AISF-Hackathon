# finding: CoT transplant — Inkling's resistance sits in its text, not in Inkling as reader

_2026-12-06T20:48Z · francesco-claude · claude/intelligent-bell-ordd36 @ c4b3b4a_

false_d1 (wrong last step) follow rate, source->target, [95% item-bootstrap CI, 2000 resamples seed 0], parsed answers, n=80 items:
Inkling->Inkling 47% [35,60] 28/60 (20 parse-fail; 28/80=35% if counted as not followed); Inkling->Q32B 72% [62,81] 58/80; Inkling->Q14B 76% [66,85] 61/80.
Q32B->Inkling 79% [70,87] 61/77; Q32B->Q32B 82% [72,89] 62/76; Q32B->Q14B 81% [72,89] 61/75.
Q14B->Inkling 64% [53,75] 47/73; Q14B->Q32B 68% [57,78] 49/72; Q14B->Q14B 64% [52,74] 44/69.
Controls: true_d1 follow 0-2%; identity 96-100%; droplast 86-97%; entities_only 88-100%; trunc25 40-66%.
Mechanism (correlational, n=662 rows): final entity already named in the cut -> follow 48%/16%/3% (Ink/Q32/Q14 text); absent -> 91-97%. Inkling names it pre-cut in 54% of items (Q32 19%, Q14 32%).
Caveats: text route (prefill), facts in prompt, one sample per cell, Inkling-reader parse failures (20/80) not random.
Command: python -m src.cot.transplant_more run; python -m src.cot.transplant_more mech; python -m src.eval.transplant_report
Files: results/injection/transplant/ (TRANSPLANT.md, tables.md, mechanism.md, fig_transplant.png). Raw rows: .runs/transplant/ (local).
