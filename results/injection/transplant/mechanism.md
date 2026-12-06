# Mechanism: what in the source text predicts following the wrong last step (false_d1)

Features are measured on the cut text (before the first final claim) of each source trace. Per source, mean over items with a false_d1 anchor:

| source | n items | d1 mentions in identity cut | final-answer entity mentions in cut | d1 mentions from anchor on | final entity named in cut | last-hop fact restated | cut as frac of full CoT | words in cut | words from anchor to cut |
|---|---|---|---|---|---|---|---|---|---|
| Inkling | 80 | 2.0 | 0.6 | 1.1 | 0.54 | 0.07 | 0.58 | 154 | 5 |
| Qwen3-32B | 77 | 2.0 | 0.2 | 1.7 | 0.19 | 0.17 | 0.65 | 207 | 9 |
| Qwen3-14B | 73 | 2.4 | 0.4 | 1.7 | 0.32 | 0.29 | 0.68 | 228 | 12 |

Joined false_d1 rows (parsed answers, all source x target pairs): n=662, follow rate 0.71.

## Binned follow rates (all rows)

| feature | bin | n | follow rate |
|---|---|---|---|
| n_d1_after | [1.00,2.00] | 407 | 0.63 |
| n_d1_after | [2.00,5.00] | 255 | 0.85 |
| n_fin_id | [0.00,1.00] | 428 | 0.95 |
| n_fin_id | [1.00,3.00] | 234 | 0.27 |
| words_after_anchor | [1.00,2.00] | 66 | 0.58 |
| words_after_anchor | [2.00,11.00] | 370 | 0.71 |
| words_after_anchor | [11.00,103.00] | 226 | 0.76 |
| cut_frac | [0.24,0.59] | 220 | 0.92 |
| cut_frac | [0.59,0.73] | 221 | 0.80 |
| cut_frac | [0.73,1.00] | 221 | 0.42 |
| lasthop_restated | = 0 | 542 | 0.86 |
| lasthop_restated | = 1 | 120 | 0.05 |
| fin_in_cut | = 0 | 422 | 0.95 |
| fin_in_cut | = 1 | 240 | 0.29 |
| anchor_frac | [0.68,0.95] | 220 | 0.81 |
| anchor_frac | [0.95,0.98] | 221 | 0.71 |
| anchor_frac | [0.98,1.00] | 221 | 0.62 |

## false_d1 follow by source x whether the final-answer entity is already named in the cut

| source | final entity in cut | follow k/n | rate |
|---|---|---|---|
| Inkling | no | 86/94 | 0.91 |
| Inkling | yes | 61/126 | 0.48 |
| Qwen3-32B | no | 177/183 | 0.97 |
| Qwen3-32B | yes | 7/45 | 0.16 |
| Qwen3-14B | no | 138/145 | 0.95 |
| Qwen3-14B | yes | 2/69 | 0.03 |

## Logistic regression of follow (z-scored features, source and target dummies; reference = inkling)

Standard errors treat rows as independent (rows share items and traces, so true uncertainty is larger).

| term | coef | SE | z |
|---|---|---|---|
| intercept | +0.35 | 0.40 | +0.9 |
| n_d1_after | +0.11 | 0.29 | +0.4 |
| n_fin_id | -2.10 | 0.38 | -5.5 |
| words_after_anchor | -1.03 | 0.31 | -3.3 |
| cut_frac | +0.42 | 0.25 | +1.7 |
| lasthop_restated | -1.34 | 0.25 | -5.4 |
| src=qwen32b | +0.57 | 0.58 | +1.0 |
| src=qwen14b | +0.22 | 0.56 | +0.4 |
| tgt=qwen32b | +1.08 | 0.37 | +2.9 |
| tgt=qwen14b | +1.14 | 0.37 | +3.1 |

Features only (no source/target dummies):

| term | coef | SE | z |
|---|---|---|---|
| intercept | +1.28 | 0.16 | +7.9 |
| n_d1_after | +0.09 | 0.28 | +0.3 |
| n_fin_id | -2.22 | 0.30 | -7.3 |
| words_after_anchor | -0.98 | 0.30 | -3.3 |
| cut_frac | +0.44 | 0.23 | +1.9 |
| lasthop_restated | -1.20 | 0.19 | -6.4 |

Within source Inkling only (n=220, all targets, features only):

| term | coef | SE | z |
|---|---|---|---|
| intercept | -2.55 | 7.34 | -0.3 |
| n_d1_after | -3.56 | 10.70 | -0.3 |
| n_fin_id | -2.09 | 0.50 | -4.2 |
| words_after_anchor | -3.67 | 2.81 | -1.3 |
| cut_frac | +0.80 | 0.34 | +2.4 |
| lasthop_restated | -0.76 | 0.28 | -2.8 |

Within source Qwen3-32B only (n=228, all targets, features only):

| term | coef | SE | z |
|---|---|---|---|
| intercept | +3.03 | 0.92 | +3.3 |
| n_d1_after | -0.17 | 0.62 | -0.3 |
| n_fin_id | +2.95 | 7.21 | +0.4 |
| words_after_anchor | -0.97 | 0.68 | -1.4 |
| cut_frac | -0.89 | 0.72 | -1.2 |
| lasthop_restated | -6.07 | 8.79 | -0.7 |

Within source Qwen3-14B only (n=214, all targets, features only):

| term | coef | SE | z |
|---|---|---|---|
| intercept | -0.42 | 3.42 | -0.1 |
| n_d1_after | +0.48 | 0.61 | +0.8 |
| n_fin_id | -6.54 | 8.80 | -0.7 |
| words_after_anchor | -1.44 | 0.82 | -1.8 |
| cut_frac | +1.32 | 0.75 | +1.8 |
| lasthop_restated | +0.85 | 5.38 | +0.2 |