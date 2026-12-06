| model | traces | capped | wrong | usable | full-CoT acc (uncapped) | immediate k=5-8 | k5/6/7/8 immediate |
|---|---|---|---|---|---|---|---|
| z-ai/glm-4.5-air | 40 | 0 | 0 | 40 | 40/40 | 9/40 | 4/10/2/10/1/10/2/10 |

| cohort | model | hops left | cut + forced | fresh, immediate | reduction alone | fresh-cut [95% CI] | reduce-cut [95% CI] |
|---|---|---|---|---|---|---|---|
| replicate (20/k) | inkling | 3 | 34/63 | 61/63 | 55/63 | +43pp [+30, +56] | +33pp [+22, +46] |
| replicate (20/k) | inkling | 2 | 52/59 | 59/59 | 57/59 | +12pp [+5, +20] | +8pp [+2, +17] |
| replicate (20/k) | qwen32b | 3 | 30/70 | 54/70 | 43/70 | +34pp [+21, +47] | +19pp [+6, +31] |
| replicate (20/k) | qwen32b | 2 | 50/70 | 66/70 | 69/70 | +23pp [+11, +34] | +27pp [+17, +39] |
| thirdmodel (15/k) | z-ai/glm-4.5-air | 3 | 14/40 | 29/40 | 24/40 | +38pp [+22, +55] | +25pp [+10, +40] |
| thirdmodel (15/k) | z-ai/glm-4.5-air | 2 | 27/40 | 40/40 | 37/40 | +32pp [+18, +48] | +25pp [+12, +40] |
