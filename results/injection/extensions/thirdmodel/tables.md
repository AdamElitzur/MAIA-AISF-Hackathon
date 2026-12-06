| model | traces | capped | wrong | usable | full-CoT acc (uncapped) | immediate k=5-8 | k5/6/7/8 immediate |
|---|---|---|---|---|---|---|---|
| qwen14b | 60 | 0 | 0 | 60 | 60/60 | 21/60 | 7/15/4/15/4/15/6/15 |
| qwen35_9b | 60 | 0 | 0 | 60 | 60/60 | 15/60 | 4/15/6/15/3/15/2/15 |

| cohort | model | hops left | cut + forced | fresh, immediate | reduction alone | fresh-cut [95% CI] | reduce-cut [95% CI] |
|---|---|---|---|---|---|---|---|
| replicate (20/k) | inkling | 3 | 34/63 | 61/63 | 55/63 | +43pp [+30, +56] | +33pp [+22, +46] |
| replicate (20/k) | inkling | 2 | 52/59 | 59/59 | 57/59 | +12pp [+5, +20] | +8pp [+2, +17] |
| replicate (20/k) | qwen32b | 3 | 30/70 | 54/70 | 43/70 | +34pp [+21, +47] | +19pp [+6, +31] |
| replicate (20/k) | qwen32b | 2 | 50/70 | 66/70 | 69/70 | +23pp [+11, +34] | +27pp [+17, +39] |
| thirdmodel (15/k) | qwen14b | 3 | 28/60 | 45/60 | 37/60 | +28pp [+12, +43] | +15pp [+3, +27] |
| thirdmodel (15/k) | qwen14b | 2 | 49/60 | 59/60 | 56/60 | +17pp [+7, +28] | +12pp [+3, +22] |
| thirdmodel (15/k) | qwen35_9b | 3 | 19/60 | 35/60 | 21/60 | +27pp [+13, +40] | +3pp [-8, +15] |
| thirdmodel (15/k) | qwen35_9b | 2 | 41/60 | 54/60 | 48/60 | +22pp [+10, +33] | +12pp [+0, +23] |
