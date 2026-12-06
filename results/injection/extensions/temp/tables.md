| model | arm | items | acc T=0.7 (sample-level) [Wilson] | item-mean acc | acc T=0 same items | mean per-item agreement with own modal answer | all-3-same |
|---|---|---|---|---|---|---|---|
| inkling | cut | 32 | 57/96 (59%) [49,69] | 59% | 53% | 0.81 | 17/32 |
| inkling | fresh | 32 | 91/96 (95%) [88,98] | 95% | 94% | 0.99 | 31/32 |
| qwen32b | cut | 32 | 40/96 (42%) [32,52] | 42% | 41% | 0.79 | 15/32 |
| qwen32b | fresh | 32 | 71/96 (74%) [64,82] | 74% | 75% | 0.93 | 25/32 |

| model | items | fresh - cut at T=0.7 [item-clustered 95% bootstrap] | same items at T=0 |
|---|---|---|---|
| inkling | 32 | +35pp [+24, +48] | +41pp |
| qwen32b | 32 | +32pp [+18, +47] | +34pp |

rows 384; unparsed {'inkling': 3}
