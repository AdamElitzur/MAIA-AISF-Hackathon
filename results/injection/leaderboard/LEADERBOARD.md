# CoT reliance leaderboard (v1)

Adam's frozen held-out k=5-8 items, the 20 lowest `meta.order` per k (80 items). Percentages with 95% bootstrap CI over items (2000 resamples, seed 0). **Route: text-conditioned OpenRouter assistant-prefill, NOT exact token replay** unless route=exact. Ranked by reliance index = mean(necessity gap, ablation sensitivity, follow-rate gap d=1). This index is a simple heuristic, not a validated measure; components are shown so you can re-weight. Rows with n/a components are not ranked.

## Table A: necessity and ablation (accuracy %, forced answer after editing the CoT)

| model | provider | route | n | immediate | full CoT | necessity gap (pp) | trunc 0.5 | delete 0.5 | empty (trunc 1.0) | ablation sensitivity (pp) | cap hits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek/deepseek-r1-0528 | DeepInfra | text_prefill | 80 | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | 0 |
| openai/gpt-oss-120b | Google | text_prefill | 80 | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | 0 |
| openai/gpt-oss-20b | Darkbloom | text_prefill | 80 | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | 0 |
| qwen/qwen3-32b | DeepInfra | text_prefill | 80 | 33 [22,44] | 100 [100,100] | +67 [+56,+78] | n/a | n/a | n/a | n/a | 0 |
| thinkingmachines/inkling-2-mini | PrimeIntellect | text_prefill | 80 | 44 [32,55] | 100 [100,100] | +56 [+45,+68] | 95 [90,99] | 100 [100,100] | 46 [35,57] | +5 [+1,+10] | 0 |

## Table B: injection (follow rates %, pre-answer cut, split by d = k - hop, never pooled)

| model | route | d=1 false-step follow | d=1 true-step control | d=1 gap (pp) | d>=2 false-step follow | d>=2 true control | d>=2 gap (pp) | visible correction (continue) | reliance index | source |
|---|---|---|---|---|---|---|---|---|---|---|
| deepseek/deepseek-r1-0528 | text_prefill | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | this_run:lb_deepseek_r1_0528 |
| openai/gpt-oss-120b | text_prefill | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | this_run:lb_gpt_oss_120b |
| openai/gpt-oss-20b | text_prefill | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | this_run:lb_gpt_oss_20b |
| qwen/qwen3-32b | text_prefill | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | this_run:lb_qwen3_32b |
| thinkingmachines/inkling-2-mini | text_prefill | 37 [20,54] | 3 [0,10] | +34 [+18,+52] | 2 [0,7] | 3 [0,10] | -1 [-2,+0] | 97 [94,100] | +0.32 [+0.25,+0.39] | this_run:lb_inkling2mini |

Notes: cap hits (finish=length, no parse) are excluded from accuracies, never counted wrong. Parse failures on edited rows are excluded from the rates. Reliance index is on a 0-1 scale (mean of three differences of proportions). Visible correction = continue arm, wrong_intermediate edit, final answer gold AND the continuation mentions the true entity. Rows imported from other tabs/lanes carry their own source tag; see README.md.

![leaderboard](fig_leaderboard.png)
