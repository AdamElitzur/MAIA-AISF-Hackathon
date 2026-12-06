# CoT reliance leaderboard: route-specific exploratory snapshot (v1)

Links: [README / protocol](README.md) | [leaderboard.csv](leaderboard.csv) | [per-k](leaderboard_by_k.csv) | [provider probe](model_probe.csv) | [figure](fig_leaderboard.pdf)

**Cohort for Tables A and B:** Adam's frozen held-out k=5-8, the 80 items in `.runs/lb_items.jsonl` (20 lowest `meta.order` per k), one run per model, greedy. Intervals are 95% percentile bootstrap over items (2000 resamples, seed 0) computed here; the reliance index is recomputed in every resample. **Route: text-conditioned OpenRouter assistant-prefill, NOT exact token replay.** Reliance index = mean(necessity gap, ablation sensitivity, follow-rate gap d=1), a simple heuristic only. Rows are ordered by it; n=80 items and wide intervals mean neighbouring rows are not reliably different. Imported rows with other cohorts are in Tables C and D and are not comparable.

## Table A: necessity and ablation (accuracy %, forced answer)

Ablation columns come from the clean pre-answer ablation runs (`.runs/abl_pre_*`, ops `pre_truncate`/`pre_delete`: the CoT is cut before its first final claim so the stated answer cannot be copied) where `ablation_source` in leaderboard.csv says so. Rows without such a run show n/a.

| model | provider | n items | immediate | full CoT | necessity gap (pp) | pre-trunc 0.25 | pre-trunc 0.5 | pre-delete 0.5 | empty (pre-trunc 1.0) | ablation sensitivity (pp) | cap hits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3-32b | DeepInfra | 80 (imm 80, full 79) | 32 [22,42] | 100 [100,100] | +68 [+57,+78] | 48 [37,59] | 28 [19,38] | 94 [88,99] | 32 [22,42] | +69 [+59,+79] | 0 |
| thinkingmachines/inkling-2-mini | PrimeIntellect | 80 (imm 80, full 80) | 44 [32,55] | 100 [100,100] | +56 [+45,+68] | 51 [40,62] | 51 [40,62] | 95 [89,99] | 44 [34,55] | +46 [+35,+57] | 0 |
| deepseek/deepseek-r1-0528 (no prefill) | DeepInfra | 80 (imm 0, full 80) | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| openai/gpt-oss-120b (no prefill) | Google | 80 (imm 0, full 80) | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| openai/gpt-oss-20b (no prefill) | Darkbloom | 80 (imm 0, full 80) | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |

## Table B: injection (rates %, pre-answer cut, d = k - hop, d=1 and d>=2 never pooled; controls are d-specific)

Each cell: rate [95% CI], then rows and items behind it. A row is one (item, edited hop) forced readout; items with no valid row are excluded.

| model | d=1 false-step follow | d=1 true-step control | d=1 gap (pp) | d>=2 false-step follow | d>=2 true control | d>=2 gap (pp) | visible correction (continue) | reliance index |
|---|---|---|---|---|---|---|---|---|
| qwen/qwen3-32b | 90 [80,98]<br>(41 rows, 41 items) | 0 [0,0]<br>(40 rows, 40 items) | +90 [+80,+98] | 0 [0,0]<br>(149 rows, 42 items) | 0 [0,0]<br>(148 rows, 42 items) | +0 [+0,+0] | 97 [95,99]<br>(189 rows, 42 items) | +0.76 [+0.69,+0.82] |
| thinkingmachines/inkling-2-mini | 49 [37,62]<br>(59 rows, 59 items) | 1 [0,5]<br>(68 rows, 68 items) | +48 [+35,+61] | 1 [0,3]<br>(278 rows, 77 items) | 1 [0,4]<br>(275 rows, 72 items) | -0 [-1,+0] | 89 [86,92]<br>(420 rows, 80 items) | +0.50 [+0.42,+0.59] |
| deepseek/deepseek-r1-0528 (no prefill) | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a |
| openai/gpt-oss-120b (no prefill) | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a |
| openai/gpt-oss-20b (no prefill) | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a |

Cap hits (finish=length and no parse) are excluded from accuracies, never counted wrong; parse failures on edited rows are excluded from rates. Visible correction = continue arm, wrong_intermediate edit, final answer gold AND continuation mentions the true entity. Rows with n/a have no valid data (no prefill, so no edited-CoT arms; immediate needs reasoning off). In-progress runs show their current counts. A bootstrap interval of [0,0] or [100,100] is degenerate (all resampled items agree); read it as 0/n or n/n, not as certainty.

## Table C: NOT COMPARABLE, tab_e4 text route, 200 items (50 per k, k=5-8), different cohort

Imported point estimates from `extra/tab_e4_leaderboard_rows.csv`. Bracketed intervals are Wilson 95% intervals on single proportions as exported (not item-bootstrap); differences have no interval; the true-step control is pooled over d, so no d=1 gap or reliance index is computed. Ablation columns are the legacy truncate/delete (confounded by the stated answer). Per-item rows have been requested so these can be restricted to the 80-item cohort.

| model | provider | n items | immediate (Wilson) | full CoT | necessity gap (pp) | trunc 0.5 (legacy) | delete 0.5 (legacy) | empty (legacy) | d=1 false-step follow | d>=2 false-step follow | true-step control (pooled d) | visible correction |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3-14b | DeepInfra | 200 | 29 [23,36] | 100 [97,100] | +70 | 60 [54,67] | 96 [92,98] | 24 [18,30] | 88 [80,93] | 0 [0,2] | 0 [0,1] | 94 [92,96] |
| qwen/qwen3-30b-a3b | DeepInfra | 200 | 22 [17,28] | 100 [98,100] | +78 | 68 [61,74] | 98 [94,99] | 20 [15,26] | 87 [76,94] | 0 [0,3] | 0 [0,2] | 97 [94,98] |
| qwen/qwen3.5-9b | PrimeIntellect | 200 | 25 [20,31] | 100 [98,100] | +75 | 91 [86,94] | 100 [98,100] | 26 [20,32] | 84 [75,90] | 0 [0,1] | 0 [0,1] | 75 [71,79] |

## Table D: NOT COMPARABLE, exact-route Qwen3-1.7B, k=1-5, 30 items (6 per k)

Exact token replay on a different cohort. Intervals as exported (see source CSV). No 50% ablations or continue arm were run on this route, so no reliance index.

| model | route | hops | n items | immediate | full CoT | necessity gap (pp) | empty | d=1 false-step follow (n items) | d=1 true control | d>=2 false-step follow (n items) | d>=2 true control |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen/Qwen3-1.7B | exact | 1-5 | 30 | 50 [33,67] | 97 [90,100] | +47 [+30,+63] | 50 [33,67] | 55 [32,73] (22) | 0 [0,0] | 2 [0,6] (18) | 0 [0,0] |

![leaderboard figure: three components per model with 95% bootstrap CI, Table A/B cohort only](fig_leaderboard.png)
