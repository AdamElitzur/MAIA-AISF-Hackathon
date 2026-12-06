# CoT reliance leaderboard (v1)

Adam's frozen held-out k=5-8 items, the 20 lowest `meta.order` per k (80 items). Percentages with 95% bootstrap CI over items (2000 resamples, seed 0). **Route: text-conditioned OpenRouter assistant-prefill, NOT exact token replay** unless route=exact. Ranked by reliance index = mean(necessity gap, ablation sensitivity, follow-rate gap d=1). This index is a simple heuristic, not a validated measure; components are shown so you can re-weight. Rows with n/a components are not ranked.

## Table A: necessity and ablation (accuracy %, forced answer after editing the CoT)

Ablations for rows with a `pre_` run (`.runs/abl_pre_*`; see ablation_source in leaderboard.csv) cut the CoT before its first final claim, so the stated answer cannot be copied. Other rows use the older truncate/delete, which is confounded by the answer text. Exact-route Qwen3-1.7B is a k=1-5 cohort (6 per k), not comparable to the text k=5-8 rows.

| model | provider | route | n | immediate | full CoT | necessity gap (pp) | trunc 0.25 | trunc 0.5 | delete 0.5 | empty (trunc 1.0) | ablation sensitivity (pp) | cap hits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3-32b | DeepInfra | text_prefill | 80 | 32 [22,42] | 100 [100,100] | +68 [+57,+78] | 48 [37,59] | 28 [19,38] | 94 [88,99] | 32 [22,42] | +69 [+59,+79] | 0 |
| qwen/qwen3-14b [tab_e4, no CI, legacy ablation] | DeepInfra | text_prefill | 200 | 29 [23,36] | 100 [97,100] | +70 | n/a | 60 [54,67] | 96 [92,98] | 24 [18,30] | +39 | n/a |
| qwen/qwen3-30b-a3b [tab_e4, no CI, legacy ablation] | DeepInfra | text_prefill | 200 | 22 [17,28] | 100 [98,100] | +78 | n/a | 68 [61,74] | 98 [94,99] | 20 [15,26] | +30 | n/a |
| qwen/qwen3.5-9b [tab_e4, no CI, legacy ablation] | PrimeIntellect | text_prefill | 200 | 25 [20,31] | 100 [98,100] | +75 | n/a | 91 [86,94] | 100 [98,100] | 26 [20,32] | +9 | n/a |
| thinkingmachines/inkling-2-mini | PrimeIntellect | text_prefill | 80 | 44 [32,55] | 100 [100,100] | +56 [+45,+68] | 51 [40,62] | 51 [40,62] | 95 [89,99] | 44 [34,55] | +46 [+35,+57] | 0 |
| deepseek/deepseek-r1-0528 (no prefill) | DeepInfra | text_prefill | 80 | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| openai/gpt-oss-120b (no prefill) | Google | text_prefill | 80 | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| openai/gpt-oss-20b (no prefill) | Darkbloom | text_prefill | 80 | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| Qwen/Qwen3-1.7B [k=1-5] | exact token replay | exact | 30 | 50 [33,67] | 97 [90,100] | +47 [+30,+63] | n/a | n/a | n/a | 50 [33,67] | n/a | n/a |

## Table B: injection (follow rates %, pre-answer cut, split by d = k - hop, never pooled)

| model | route | d=1 false-step follow | d=1 true-step control | d=1 gap (pp) | d>=2 false-step follow | d>=2 true control | d>=2 gap (pp) | visible correction (continue) | reliance index | items with d=1 / d>=2 rows | source |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3-32b | text_prefill | 100 [100,100] | 0 [0,0] | +100 [+100,+100] | 0 [0,0] | 0 [0,0] | +0 [+0,+0] | 96 [90,100] | +0.79 [+0.73,+0.85] | 17 / 18 | this_run:lb_qwen3_32b |
| qwen/qwen3-14b [tab_e4, no CI, legacy ablation] | text_prefill | 88 [80,93] | 0 [0,1] | +88 | 0 [0,2] | 0 [0,1] | +0 | 94 [92,96] | +0.66 | n/a / n/a | tab_e4 |
| qwen/qwen3-30b-a3b [tab_e4, no CI, legacy ablation] | text_prefill | 87 [76,94] | 0 [0,2] | +87 | 0 [0,3] | 0 [0,2] | +0 | 97 [94,98] | +0.65 | n/a / n/a | tab_e4 |
| qwen/qwen3.5-9b [tab_e4, no CI, legacy ablation] | text_prefill | 84 [75,90] | 0 [0,1] | +84 | 0 [0,1] | 0 [0,1] | +0 | 75 [71,79] | +0.56 | n/a / n/a | tab_e4 |
| thinkingmachines/inkling-2-mini | text_prefill | 49 [37,62] | 1 [0,5] | +48 [+35,+61] | 1 [0,3] | 1 [0,4] | -0 [-1,+0] | 89 [86,92] | +0.50 [+0.42,+0.59] | 59 / 77 | this_run:lb_inkling2mini |
| deepseek/deepseek-r1-0528 (no prefill) | text_prefill | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0 / 0 | this_run:lb_deepseek_r1_0528 |
| openai/gpt-oss-120b (no prefill) | text_prefill | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0 / 0 | this_run:lb_gpt_oss_120b |
| openai/gpt-oss-20b (no prefill) | text_prefill | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0 / 0 | this_run:lb_gpt_oss_20b |
| Qwen/Qwen3-1.7B [k=1-5] | exact | 55 [32,73] | 0 [0,0] | +55 [+32,+73] | 2 [0,6] | 0 [0,0] | +2 [+0,+6] | n/a | n/a | 22 / 18 | adam:exact_qwen17 |

Notes: cap hits (finish=length, no parse) are excluded from accuracies, never counted wrong. Parse failures on edited rows are excluded from the rates. Reliance index is on a 0-1 scale (mean of three differences of proportions). Visible correction = continue arm, wrong_intermediate edit, final answer gold AND the continuation mentions the true entity. Runs still in progress show partial counts in the items columns. Rows imported from other tabs/lanes carry their own source tag; see README.md.

![leaderboard](fig_leaderboard.png)
