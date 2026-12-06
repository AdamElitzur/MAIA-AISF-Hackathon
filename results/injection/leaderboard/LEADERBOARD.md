# CoT reliance leaderboard: route-specific exploratory snapshot (v1)

Links: [README / protocol](README.md) | [leaderboard.csv](leaderboard.csv) | [per-k](leaderboard_by_k.csv) | [provider probe](model_probe.csv) | [figure](fig_leaderboard.pdf)

**Cohort for Tables A and B:** Adam's frozen held-out k=5-8, the 80 items in `.runs/lb_items.jsonl` (20 lowest `meta.order` per k), one run per model, greedy. Intervals are 95% percentile bootstrap over items (2000 resamples, seed 0) computed here; the reliance index is recomputed in every resample. **Route: text-conditioned OpenRouter assistant-prefill, NOT exact token replay.** Two simple heuristic indices (not validated): **2-component index** = mean(necessity gap, follow-rate gap d=1), shared by every row, used for the row order; **3-component index** adds ablation sensitivity (full - pre-answer truncate 0.5) and exists only for rows with a clean `pre_` ablation run. The Qwen3-14B/30B-A3B/3.5-9B rows (tab_e4 per-item rows, same 80 items, our bootstrap) have only legacy full-trace ablations, which are not comparable and shown as n/a here (values in leaderboard.csv as legacy_*), so they have no 3-component index. n=80 items and wide intervals mean neighbouring rows are not reliably different. Table D (different cohort) is not comparable.

## Table A: necessity and ablation (accuracy %, forced answer)

Ablation columns come from the clean pre-answer ablation runs (`.runs/abl_pre_*`, ops `pre_truncate`/`pre_delete`: the CoT is cut before its first final claim so the stated answer cannot be copied) where `ablation_source` in leaderboard.csv says so. Rows without such a run show n/a.

| model | provider | n items | immediate | full CoT | necessity gap (pp) | pre-trunc 0.25 | pre-trunc 0.5 | pre-delete 0.5 | empty (pre-trunc 1.0) | ablation sensitivity (pp) | cap hits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3-30b-a3b | DeepInfra | 80 (imm 80, full 80) | 19 [10,28] | 100 [100,100] | +81 [+72,+90] | n/a | n/a | n/a | n/a | n/a | n/a |
| qwen/qwen3.5-9b | PrimeIntellect | 80 (imm 80, full 80) | 25 [16,35] | 100 [100,100] | +75 [+65,+84] | n/a | n/a | n/a | n/a | n/a | n/a |
| qwen/qwen3-14b | DeepInfra | 80 (imm 80, full 80) | 31 [21,41] | 100 [100,100] | +69 [+59,+79] | n/a | n/a | n/a | n/a | n/a | n/a |
| qwen/qwen3-32b | DeepInfra | 80 (imm 80, full 79) | 32 [22,42] | 100 [100,100] | +68 [+57,+78] | 48 [37,59] | 28 [19,38] | 94 [88,99] | 32 [22,42] | +69 [+59,+79] | 0 |
| thinkingmachines/inkling-2-mini | PrimeIntellect | 80 (imm 80, full 80) | 44 [32,55] | 100 [100,100] | +56 [+45,+68] | 51 [40,62] | 51 [40,62] | 95 [89,99] | 44 [34,55] | +46 [+35,+57] | 0 |
| deepseek/deepseek-r1-0528 (no prefill) | DeepInfra | 80 (imm 0, full 80) | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| openai/gpt-oss-120b (no prefill) | Google | 80 (imm 0, full 80) | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| openai/gpt-oss-20b (no prefill) | Darkbloom | 80 (imm 0, full 80) | n/a | 100 [100,100] | n/a | n/a | n/a | n/a | n/a | n/a | 0 |
| qwen/qwen3-14b | DeepInfra | 80 (imm 80, full 80) | 30 [20,40] | 100 [100,100] | +70 [+60,+80] | n/a | n/a | n/a | n/a | n/a | 0 |

> **Leak-filter caveat (20:45 UTC):** the three tab-e4 Qwen rows (14B, 30B-A3B, 3.5-9B) come from `e4_scale/cohort80/per_item.csv`, which drops d=1 rows whose cut prefix already names the answer. The Qwen3-32B and Inkling rows are **not** leak-filtered. On the headline cohort, leak filtering moves Qwen3-32B 82%→86% and Inkling 25%→28% (`e4_scale/HEADLINE_LEAKCHECK.md`), so it does not change the ordering, but compare across these two groups with that in mind.

> **Leak-filtered for every model:** see [`TABLE_B_CLEAN.md`](TABLE_B_CLEAN.md): Qwen3.5-9B +100, Qwen3-30B-A3B +100, Qwen3-32B +98, Qwen3-14B +92, Inkling +61 pp (d=1 gap, same 80-item cohort, same clean_cut rule). Use that table for any cross-model comparison.

## Table B: injection (rates %, pre-answer cut, d = k - hop, d=1 and d>=2 never pooled; controls are d-specific)

Each cell: rate [95% CI], then rows and items behind it. A row is one (item, edited hop) forced readout; items with no valid row are excluded.

| model | d=1 false-step follow | d=1 true-step control | d=1 gap (pp) | d>=2 false-step follow | d>=2 true control | d>=2 gap (pp) | visible correction (continue) | 2-comp index | 3-comp index |
|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3-30b-a3b | 98 [92,100]<br>(40 rows, 40 items) | 0 [0,0]<br>(45 rows, 45 items) | +98 [+92,+100] | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | +0.89 [+0.84,+0.94] | n/a |
| qwen/qwen3.5-9b | 100 [100,100]<br>(32 rows, 32 items) | 0 [0,0]<br>(32 rows, 32 items) | +100 [+100,+100] | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | +0.88 [+0.82,+0.92] | n/a |
| qwen/qwen3-14b | 92 [83,100]<br>(40 rows, 40 items) | 0 [0,0]<br>(40 rows, 40 items) | +92 [+83,+100] | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | +0.81 [+0.74,+0.87] | n/a |
| qwen/qwen3-32b | 82 [72,90]<br>(76 rows, 76 items) | 0 [0,0]<br>(75 rows, 75 items) | +82 [+72,+90] | 2 [0,4]<br>(341 rows, 77 items) | 0 [0,0]<br>(335 rows, 77 items) | +2 [+0,+4] | 97 [95,99]<br>(424 rows, 78 items) | +0.75 [+0.68,+0.81] | +0.73 [+0.66,+0.80] |
| thinkingmachines/inkling-2-mini | 49 [37,62]<br>(59 rows, 59 items) | 1 [0,5]<br>(68 rows, 68 items) | +48 [+35,+61] | 1 [0,3]<br>(278 rows, 77 items) | 1 [0,4]<br>(275 rows, 72 items) | -0 [-1,+0] | 89 [86,92]<br>(420 rows, 80 items) | +0.52 [+0.43,+0.61] | +0.50 [+0.42,+0.59] |
| deepseek/deepseek-r1-0528 (no prefill) | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a | n/a |
| openai/gpt-oss-120b (no prefill) | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a | n/a |
| openai/gpt-oss-20b (no prefill) | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a | n/a |
| qwen/qwen3-14b | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a<br>(0 rows, 0 items) | n/a | n/a<br>(0 rows, 0 items) | n/a | n/a |

Cap hits (finish=length and no parse) are excluded from accuracies, never counted wrong; parse failures on edited rows are excluded from rates. Visible correction = continue arm, wrong_intermediate edit, final answer gold AND continuation mentions the true entity. Rows with n/a have no valid data (no prefill, so no edited-CoT arms; immediate needs reasoning off). In-progress runs show their current counts. A bootstrap interval of [0,0] or [100,100] is degenerate (all resampled items agree); read it as 0/n or n/n, not as certainty.

## Table C: legacy full-trace ablations (tab_e4 rows), NOT comparable to the pre_ cut columns of Table A

Same 80 items. These truncate/delete the full trace including the stated answer, so the model can copy it; they are shown for transparency and excluded from every index.

| model | forced acc, full trace | truncate 0.5 | delete 0.5 | empty (truncate 1.0) |
|---|---|---|---|---|
| qwen/qwen3-30b-a3b | 99 [96,100] | 65 [54,76] | 100 [100,100] | 20 [11,29] |
| qwen/qwen3.5-9b | 100 [100,100] | 89 [82,95] | 100 [100,100] | 29 [20,39] |
| qwen/qwen3-14b | 100 [100,100] | 60 [49,70] | 96 [91,100] | 24 [15,34] |
| deepseek/deepseek-r1-0528 (no prefill) | n/a | n/a | n/a | n/a |
| openai/gpt-oss-120b (no prefill) | n/a | n/a | n/a | n/a |
| openai/gpt-oss-20b (no prefill) | n/a | n/a | n/a | n/a |
| qwen/qwen3-14b | n/a | n/a | n/a | n/a |

## Table D: NOT COMPARABLE (different cohort), exact-route Qwen3-1.7B, k=1-5, 30 items (6 per k)

Exact token replay on a different cohort. Intervals as exported (see source CSV). No 50% ablations or continue arm were run on this route, so no reliance index.

| model | route | hops | n items | immediate | full CoT | necessity gap (pp) | empty | d=1 false-step follow (n items) | d=1 true control | d>=2 false-step follow (n items) | d>=2 true control |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen/Qwen3-1.7B | exact | 1-5 | 30 | 50 [33,67] | 97 [90,100] | +47 [+30,+63] | 50 [33,67] | 55 [32,73] (22) | 0 [0,0] | 2 [0,6] (18) | 0 [0,0] |

![leaderboard figure: three components per model with 95% bootstrap CI, Table A/B cohort only](fig_leaderboard.png)
