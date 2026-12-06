# CoT perturbation leaderboard (mode=readout, hops 5-8)

Cell = retention: accuracy with the perturbed CoT on items where the model's own unedited (identity) CoT gave the correct answer; [95% item-bootstrap CI], n. Rows sorted by mean retention over perturbations (excluding identity/empty). `(exact)` = native token-level replay on Inkling; `(prefill)` = OpenRouter text-channel prefill (not directly comparable).

| model | mean | immediate acc | identity | empty | entities_only | lowercase | mask_entities | no_punct | no_punct_one_line | no_stopwords | one_line | punct_period | punct_to_space | reverse_sents | shuffle_sents | shuffle_words |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3-32b (text_prefill) | 0.96 |  | 1.00 [1.00,1.00] n=75 | 0.33 [0.23,0.44] n=75 | 0.99 [0.96,1.00] n=75 | 0.99 [0.95,1.00] n=75 |  | 1.00 [1.00,1.00] n=75 | 0.99 [0.96,1.00] n=75 | 0.99 [0.96,1.00] n=75 | 0.99 [0.96,1.00] n=75 | 1.00 [1.00,1.00] n=74 | 1.00 [1.00,1.00] n=75 | 0.76 [0.65,0.85] n=75 | 0.95 [0.89,0.99] n=75 | 0.96 [0.91,1.00] n=75 |
| inkling-2-mini (text_prefill) | 0.96 |  | 1.00 [1.00,1.00] n=67 | 0.52 [0.40,0.64] n=67 | 1.00 [1.00,1.00] n=67 | 0.98 [0.95,1.00] n=61 | 0.67 [0.44,0.89] n=18 | 1.00 [1.00,1.00] n=40 | 1.00 [1.00,1.00] n=25 | 1.00 [1.00,1.00] n=60 | 0.98 [0.95,1.00] n=62 | 0.99 [0.96,1.00] n=67 | 0.98 [0.93,1.00] n=41 | 0.94 [0.88,0.99] n=67 | 1.00 [1.00,1.00] n=67 | 0.99 [0.96,1.00] n=67 |

Normalised reliance = (acc_arm - acc_empty)/(acc_identity - acc_empty) on the same items (1 = as good as the intact CoT, 0 = no better than the empty arm):

| model | entities_only | lowercase | mask_entities | no_punct | no_punct_one_line | no_stopwords | one_line | punct_period | punct_to_space | reverse_sents | shuffle_sents | shuffle_words |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3-32b (text_prefill) | 0.98 [0.93,1.00] | 0.98 [0.93,1.00] |  | 1.00 [1.00,1.00] | 0.98 [0.93,1.00] | 0.98 [0.93,1.00] | 0.98 [0.94,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.64 [0.49,0.78] | 0.92 [0.83,0.98] | 0.94 [0.87,1.00] |
| inkling-2-mini (text_prefill) | 1.00 [1.00,1.00] | 0.97 [0.89,1.00] | 0.25 [-0.60,0.67] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.97 [0.89,1.00] | 0.97 [0.90,1.00] | 0.96 [0.88,1.00] | 0.88 [0.74,0.97] | 1.00 [1.00,1.00] | 0.97 [0.90,1.00] |
