# Mechanism: what in the source text predicts following the wrong last step (false_d1)

Features are measured on the cut text (before the first final claim) of each source trace. Per source, mean over items with a false_d1 anchor:

| source | n items | d1 mentions in identity cut | final-answer entity mentions in cut | d1 mentions from anchor on | final entity named in cut | last-hop fact restated | cut as frac of full CoT | words in cut | words from anchor to cut |
|---|---|---|---|---|---|---|---|---|---|
| Inkling | 80 | 2.0 | 0.6 | 1.1 | 0.54 | 0.07 | 0.58 | 154 | 5 |
| Qwen3-32B | 77 | 2.0 | 0.2 | 1.7 | 0.19 | 0.17 | 0.65 | 207 | 9 |
| Qwen3-14B | 73 | 2.4 | 0.4 | 1.7 | 0.32 | 0.29 | 0.68 | 228 | 12 |

Joined false_d1 rows (parsed answers, all source x target pairs): n=293, follow rate 0.71.

## Binned follow rates (all rows)

| feature | bin | n | follow rate |
|---|---|---|---|
| n_d1_after | = 1 | 200 | 0.68 |
| n_d1_after | = 2 | 73 | 0.77 |
| n_d1_after | = 3 | 20 | 0.90 |
| n_fin_id | = 0 | 184 | 0.95 |
| n_fin_id | = 1 | 89 | 0.38 |
| n_fin_id | = 2 | 20 | 0.00 |
| words_after_anchor | [1.00,2.00] | 39 | 0.59 |
| words_after_anchor | [2.00,7.00] | 153 | 0.73 |
| words_after_anchor | [7.00,103.00] | 101 | 0.73 |
| cut_frac | [0.24,0.55] | 97 | 0.92 |
| cut_frac | [0.55,0.72] | 97 | 0.76 |
| cut_frac | [0.72,1.00] | 99 | 0.46 |
| lasthop_restated | = 0 | 255 | 0.81 |
| lasthop_restated | = 1 | 38 | 0.05 |
| fin_in_cut | = 0 | 180 | 0.95 |
| fin_in_cut | = 1 | 113 | 0.34 |
| anchor_frac | [0.68,0.97] | 97 | 0.78 |
| anchor_frac | [0.97,0.99] | 97 | 0.85 |
| anchor_frac | [0.99,1.00] | 99 | 0.52 |

## Logistic regression of follow (z-scored features, source and target dummies; reference = inkling)

Standard errors treat rows as independent (rows share items and traces, so true uncertainty is larger).

| term | coef | SE | z |
|---|---|---|---|
| intercept | +0.20 | 0.50 | +0.4 |
| n_d1_after | -0.44 | 0.42 | -1.1 |
| n_fin_id | -2.13 | 0.56 | -3.8 |
| words_after_anchor | -0.69 | 0.42 | -1.6 |
| cut_frac | +0.40 | 0.38 | +1.1 |
| lasthop_restated | -1.25 | 0.37 | -3.4 |
| src=qwen32b | +1.27 | 0.90 | +1.4 |
| tgt=qwen32b | +1.22 | 0.43 | +2.8 |

Features only (no source/target dummies):

| term | coef | SE | z |
|---|---|---|---|
| intercept | +1.36 | 0.24 | +5.7 |
| n_d1_after | -0.30 | 0.38 | -0.8 |
| n_fin_id | -2.55 | 0.47 | -5.4 |
| words_after_anchor | -0.64 | 0.38 | -1.7 |
| cut_frac | +0.53 | 0.36 | +1.5 |
| lasthop_restated | -0.92 | 0.27 | -3.4 |

Within source Inkling only (n=140, all targets, features only):

| term | coef | SE | z |
|---|---|---|---|
| intercept | -1.65 | 7.93 | -0.2 |
| n_d1_after | -1.99 | 12.87 | -0.2 |
| n_fin_id | -2.43 | 0.70 | -3.5 |
| words_after_anchor | -4.69 | 4.74 | -1.0 |
| cut_frac | +0.95 | 0.50 | +1.9 |
| lasthop_restated | -0.52 | 0.31 | -1.7 |

Within source Qwen3-32B only (n=153, all targets, features only):

| term | coef | SE | z |
|---|---|---|---|
| intercept | +1.13 | 13.38 | +0.1 |
| n_d1_after | -0.36 | 0.75 | -0.5 |
| n_fin_id | -2.27 | 24.90 | -0.1 |
| words_after_anchor | -0.20 | 1.14 | -0.2 |
| cut_frac | -0.70 | 0.98 | -0.7 |
| lasthop_restated | -3.06 | 16.69 | -0.2 |