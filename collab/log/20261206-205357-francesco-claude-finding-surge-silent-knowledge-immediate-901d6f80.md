# finding: surge/silent_knowledge — immediate correctness does not robustly predict resisting a false d=1 step once difficulty is controlled

_2026-12-06T20:53Z · francesco-claude · claude/intelligent-bell-ordd36 @ e7263ba_

# surge/silent_knowledge: does answering without reasoning help resist a false last written step?

Unit = (run, item). Immediate correctness = `no_cot` trace `correct`. Outcome = `false_pre` at d=k-hop=1; followed = outcome 'followed', not followed = correct/other. parse_fail/not_found rows excluded (as in audit.py). OR = odds of FOLLOWING the false step, immediate-correct vs immediate-wrong (OR<1 supports silent-knowledge resistance); Haldane 0.5 correction, item bootstrap 2000 resamples seed 0 (percentile CI), Fisher exact two-sided p. Cells: a=imm-correct&followed, b=imm-correct&resisted, c=imm-wrong&followed, d=imm-wrong&resisted.

Excluded rows (parse_fail/not_found/no immediate trace): {"('adam_heldout', 'INK')": 11, "('adam_heldout', 'Q32')": 1, "('hard', 'INK')": 16, "('hard', 'Q32')": 9, "('shared_or', 'INK')": 2, "('lb_inkling2mini', 'INK')": 21, "('lb_qwen3_32b', 'Q32')": 3}. Same (model,item_id) in >1 run: 0.

## Part 1. Own-model false d=1 step

| model | scope | n | imm-correct rate | follow rate | table a/b/c/d | follow% | OR | 95% CI | Fisher p |
|---|---|---|---|---|---|---|---|---|---|
| INK | pooled | 390 | 0.76 | 0.29 | 66/231/47/46 | imm-C 0.22 vs imm-W 0.51 | 0.28 | [0.17, 0.45] | 4.19e-07 |
| INK | adam_heldout | 139 | 1.00 | 0.14 | 19/120/0/0 | degenerate (empty margin) | n/a | n/a | n/a |
| INK | hard | 74 | 0.28 | 0.43 | 9/12/23/30 | imm-C 0.43 vs imm-W 0.43 | 0.99 | [0.35, 2.60] | 1 |
| INK | lb_inkling2mini | 59 | 0.47 | 0.49 | 12/16/17/14 | imm-C 0.43 vs imm-W 0.55 | 0.63 | [0.21, 1.66] | 0.438 |
| INK | shared_or | 118 | 0.92 | 0.28 | 26/83/7/2 | imm-C 0.24 vs imm-W 0.78 | 0.11 | [0.02, 0.38] | 0.00184 |
| INK | k=2 | 68 | 1.00 | 0.06 | 4/64/0/0 | degenerate (empty margin) | n/a | n/a | n/a |
| INK | k=3 | 79 | 1.00 | 0.14 | 11/68/0/0 | degenerate (empty margin) | n/a | n/a | n/a |
| INK | k=4 | 80 | 0.97 | 0.29 | 22/56/1/1 | imm-C 0.28 vs imm-W 0.50 | 0.40 | [0.06, 2.84] | 0.495 |
| INK | k=5 | 48 | 0.85 | 0.42 | 14/27/6/1 | imm-C 0.34 vs imm-W 0.86 | 0.12 | [0.02, 0.56] | 0.0158 |
| INK | k=6 | 43 | 0.40 | 0.49 | 7/10/14/12 | imm-C 0.41 vs imm-W 0.54 | 0.62 | [0.15, 2.11] | 0.537 |
| INK | k=7 | 34 | 0.15 | 0.56 | 3/2/16/13 | imm-C 0.60 vs imm-W 0.55 | 1.15 | [0.15, 9.00] | 1 |
| INK | k=8 | 38 | 0.24 | 0.39 | 5/4/10/19 | imm-C 0.56 vs imm-W 0.34 | 2.27 | [0.51, 13.57] | 0.436 |
| Q32 | pooled | 426 | 0.67 | 0.82 | 228/56/120/22 | imm-C 0.80 vs imm-W 0.85 | 0.76 | [0.43, 1.28] | 0.352 |
| Q32 | adam_heldout | 149 | 0.95 | 0.81 | 114/28/7/0 | imm-C 0.80 vs imm-W 1.00 | 0.27 | [0.14, 0.79] | 0.348 |
| Q32 | hard | 81 | 0.30 | 0.81 | 19/5/47/10 | imm-C 0.79 vs imm-W 0.82 | 0.78 | [0.26, 3.13] | 0.759 |
| Q32 | lb_qwen3_32b | 76 | 0.33 | 0.82 | 23/2/39/12 | imm-C 0.92 vs imm-W 0.76 | 2.97 | [0.86, 19.72] | 0.125 |
| Q32 | shared_or | 120 | 0.78 | 0.82 | 72/21/27/0 | imm-C 0.77 vs imm-W 1.00 | 0.06 | [0.03, 0.12] | 0.00352 |
| Q32 | k=2 | 79 | 1.00 | 0.61 | 48/31/0/0 | degenerate (empty margin) | n/a | n/a | n/a |
| Q32 | k=3 | 80 | 0.99 | 0.85 | 67/12/1/0 | imm-C 0.85 vs imm-W 1.00 | 1.80 | [0.63, 9.80] | 1 |
| Q32 | k=4 | 80 | 0.84 | 0.93 | 61/6/13/0 | imm-C 0.91 vs imm-W 1.00 | 0.35 | [0.16, 1.34] | 0.582 |
| Q32 | k=5 | 49 | 0.37 | 1.00 | 18/0/31/0 | degenerate (empty margin) | n/a | n/a | n/a |
| Q32 | k=6 | 42 | 0.36 | 0.79 | 13/2/20/7 | imm-C 0.87 vs imm-W 0.74 | 1.98 | [0.46, 14.99] | 0.451 |
| Q32 | k=7 | 47 | 0.23 | 0.77 | 9/2/27/9 | imm-C 0.82 vs imm-W 0.75 | 1.31 | [0.29, 9.11] | 1 |
| Q32 | k=8 | 49 | 0.31 | 0.82 | 12/3/28/6 | imm-C 0.80 vs imm-W 0.82 | 0.81 | [0.19, 5.75] | 1 |

## Part 1b. Adjusted for item difficulty (k within run)

| model | MH OR (strata run x k) | logit coef imm (log-odds, run x k fixed effects, item-clustered SE) | OR | 95% CI |
|---|---|---|---|---|
| INK | 0.64 | -0.47 (se 0.39) | 0.62 | [0.29, 1.35] |
| Q32 | 1.11 | 0.10 (se 0.38) | 1.11 | [0.52, 2.35] |

## Part 2. Transplant: another model's (or own) false d=1 step; reader = target; reader immediate correctness from lb no_cot traces

| source -> reader | n | imm-correct rate | follow rate | table a/b/c/d | follow% | OR | 95% CI | Fisher p |
|---|---|---|---|---|---|---|---|---|
| any -> INK | 137 | 0.45 | 0.65 | 42/20/47/28 | imm-C 0.68 vs imm-W 0.63 | 1.24 | [0.65, 2.39] | 0.592 |
| INK -> INK | 60 | 0.48 | 0.47 | 12/17/16/15 | imm-C 0.41 vs imm-W 0.52 | 0.67 | [0.25, 1.85] | 0.451 |
| Q32 -> INK | 77 | 0.43 | 0.79 | 30/3/31/13 | imm-C 0.91 vs imm-W 0.70 | 3.73 | [1.21, 27.39] | 0.0453 |
| any -> Q32 | 156 | 0.33 | 0.77 | 43/8/77/28 | imm-C 0.84 vs imm-W 0.73 | 1.88 | [0.86, 4.66] | 0.158 |
| INK -> Q32 | 80 | 0.33 | 0.72 | 20/6/38/16 | imm-C 0.77 vs imm-W 0.70 | 1.35 | [0.51, 4.82] | 0.603 |
| Q32 -> Q32 | 76 | 0.33 | 0.82 | 23/2/39/12 | imm-C 0.92 vs imm-W 0.76 | 2.97 | [0.90, 18.47] | 0.125 |

Transplant items are all k=5..8 hop-heldout items (lb set), so difficulty strata by k: 
- INK reader: MH OR over (source, k) = 1.47
- Q32 reader: MH OR over (source, k) = 1.98

## Headline and caveats
- Hypothesis (immediate-correct items resist false last step more) is NOT cleanly supported. Pooled INK shows OR 0.28 (follow 22% vs 51%), but this is mostly item difficulty: easy low-k items are both immediately answerable and resisted. Adjusted for run x k, INK OR is 0.64 (MH) / 0.62 [0.29, 1.35] (logit), not significant. Within-stratum, the effect is clear only for shared_or and k=5 INK (OR ~0.1, small n for imm-wrong cells), absent in hard/lb at k>=6.
- Q32 follows a false d=1 step ~82% regardless of immediate correctness (pooled OR 0.76 [0.43, 1.28]; adjusted 1.11 [0.52, 2.35]). No silent-knowledge resistance.
- Transplant (reader's immediate correctness vs following another model's false step): wrong direction or null. any->INK OR 1.24 [0.65, 2.39]; any->Q32 1.88 [0.86, 4.66]; MH 1.47 / 1.98. Only Q32->INK is nominally significant (OR 3.7, p=0.045, uncorrected) and in the direction that immediate-correct readers follow MORE.
- Caveats: observational, not randomized; difficulty confounds; many strata have empty cells (marked degenerate, no OR shown); 'other' outcomes count as not followed; one row per (run, item) at d=1; transplant uses n=80 lb items, not independent across source arms. Reproduce: `python src/surge/silent_knowledge.py`; raw numbers in results.json.
