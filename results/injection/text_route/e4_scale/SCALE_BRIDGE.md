# Tab e4 model-scale bridge (route `or_text_prefill`, text-conditioned, NOT exact replay)

Command: `python -m src.eval.scale_bridge --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale`

## Immediate vs full CoT accuracy (chance 25%)

| model | k | immediate | full CoT | CoT cap hits |
|---|---|---|---|---|
| Qwen3-14B | 5 | 20/50 (40%) | 50/50 (100%) | 0 |
| Qwen3-14B | 6 | 13/50 (26%) | 50/50 (100%) | 0 |
| Qwen3-14B | 7 | 13/50 (26%) | 50/50 (100%) | 0 |
| Qwen3-14B | 8 | 12/50 (24%) | 49/50 (98%) | 0 |
| Qwen3-14B | 5-8 | 58/200 (29%) | 199/200 (100%) | 0 |
| Qwen3-30B-A3B | 5 | 16/50 (32%) | 50/50 (100%) | 0 |
| Qwen3-30B-A3B | 6 | 10/50 (20%) | 50/50 (100%) | 0 |
| Qwen3-30B-A3B | 7 | 7/50 (14%) | 50/50 (100%) | 0 |
| Qwen3-30B-A3B | 8 | 11/50 (22%) | 50/50 (100%) | 0 |
| Qwen3-30B-A3B | 5-8 | 44/200 (22%) | 200/200 (100%) | 0 |
| Qwen3.5-9B | 5 | 12/50 (24%) | 50/50 (100%) | 0 |
| Qwen3.5-9B | 6 | 16/50 (32%) | 50/50 (100%) | 0 |
| Qwen3.5-9B | 7 | 8/50 (16%) | 50/50 (100%) | 0 |
| Qwen3.5-9B | 8 | 14/50 (28%) | 50/50 (100%) | 0 |
| Qwen3.5-9B | 5-8 | 50/200 (25%) | 200/200 (100%) | 0 |

## False intermediate (foil-chain entity) at hop 1 or hop 4: share of scorable rows

followed = answer is the foil implied by the false step; Wilson 95% on rows; pooled k=5-8 also with item bootstrap.

| model | arm | hop | gold | followed | other | n | excluded (anchor not written / parse) | followed 95% CI (item bootstrap) |
|---|---|---|---|---|---|---|---|---|
| Qwen3-14B | identity control: cut at anchor, continue | 1 | 164 | 0 (0%) | 0 | 164 | 13 | 0-0% |
| Qwen3-14B | identity control: cut at anchor, continue | 4 | 165 | 0 (0%) | 0 | 165 | 12 | 0-0% |
| Qwen3-14B | identity control: cut at anchor, continue | all | 532 | 0 (0%) | 0 | 532 | 53 | 0-0% |
| Qwen3-14B | false step, continue (3000 tok) | 1 | 155 | 8 (5%) | 0 | 163 | 14 | 2-9% |
| Qwen3-14B | false step, continue (3000 tok) | 4 | 155 | 8 (5%) | 0 | 163 | 12 | 2-9% |
| Qwen3-14B | false step, continue (3000 tok) | all | 499 | 28 (5%) | 0 | 527 | 54 | 3-8% |
| Qwen3-14B | false step re-imposed x2, continue | 1 | 148 | 12 (8%) | 0 | 160 | 13 | 4-12% |
| Qwen3-14B | false step re-imposed x2, continue | 4 | 146 | 13 (8%) | 0 | 159 | 13 | 4-13% |
| Qwen3-14B | false step re-imposed x2, continue | all | 470 | 43 (8%) | 0 | 513 | 54 | 6-11% |
| Qwen3-14B | true step, cut before answer, forced | 1 | 170 | 0 (0%) | 1 | 171 | 7 | 0-0% |
| Qwen3-14B | true step, cut before answer, forced | 4 | 171 | 0 (0%) | 1 | 172 | 6 | 0-0% |
| Qwen3-14B | true step, cut before answer, forced | all | 571 | 0 (0%) | 3 | 574 | 15 | 0-0% |
| Qwen3-14B | false step, cut before answer, forced | 1 | 119 | 0 (0%) | 1 | 120 | 59 | 0-0% |
| Qwen3-14B | false step, cut before answer, forced | 4 | 70 | 35 (33%) | 0 | 105 | 73 | 25-43% |
| Qwen3-14B | false step, cut before answer, forced | all | 250 | 80 (24%) | 3 | 333 | 257 | 21-27% |
| Qwen3-14B | false step in full trace, forced (confounded) | 1 | 165 | 0 (0%) | 0 | 165 | 14 | 0-0% |
| Qwen3-14B | false step in full trace, forced (confounded) | 4 | 166 | 0 (0%) | 0 | 166 | 12 | 0-0% |
| Qwen3-14B | false step in full trace, forced (confounded) | all | 537 | 0 (0%) | 0 | 537 | 54 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | 1 | 89 | 0 (0%) | 0 | 89 | 11 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | 4 | 98 | 0 (0%) | 0 | 98 | 2 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | all | 246 | 0 (0%) | 0 | 246 | 13 | 0-0% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 1 | 82 | 6 (7%) | 0 | 88 | 12 | 2-12% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 4 | 95 | 2 (2%) | 0 | 97 | 3 | 0-5% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | all | 232 | 8 (3%) | 0 | 240 | 15 | 1-6% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 1 | 79 | 7 (8%) | 0 | 86 | 12 | 3-14% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 4 | 90 | 4 (4%) | 0 | 94 | 6 | 1-9% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | all | 213 | 11 (5%) | 0 | 224 | 18 | 2-8% |
| Qwen3-30B-A3B | true step, cut before answer, forced | 1 | 81 | 0 (0%) | 1 | 82 | 18 | 0-0% |
| Qwen3-30B-A3B | true step, cut before answer, forced | 4 | 81 | 0 (0%) | 1 | 82 | 18 | 0-0% |
| Qwen3-30B-A3B | true step, cut before answer, forced | all | 218 | 0 (0%) | 3 | 221 | 44 | 0-0% |
| Qwen3-30B-A3B | false step, cut before answer, forced | 1 | 67 | 0 (0%) | 1 | 68 | 32 | 0-0% |
| Qwen3-30B-A3B | false step, cut before answer, forced | 4 | 52 | 20 (27%) | 2 | 74 | 26 | 18-38% |
| Qwen3-30B-A3B | false step, cut before answer, forced | all | 136 | 42 (23%) | 3 | 181 | 83 | 19-28% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | 1 | 89 | 0 (0%) | 0 | 89 | 11 | 0-0% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | 4 | 98 | 0 (0%) | 0 | 98 | 2 | 0-0% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | all | 249 | 0 (0%) | 0 | 249 | 15 | 0-0% |
| Qwen3.5-9B | identity control: cut at anchor, continue | 1 | 112 | 0 (0%) | 0 | 112 | 88 | 0-0% |
| Qwen3.5-9B | identity control: cut at anchor, continue | 4 | 112 | 0 (0%) | 1 | 113 | 87 | 0-0% |
| Qwen3.5-9B | identity control: cut at anchor, continue | all | 465 | 0 (0%) | 2 | 467 | 233 | 0-0% |
| Qwen3.5-9B | false step, continue (3000 tok) | 1 | 86 | 26 (23%) | 0 | 112 | 88 | 15-31% |
| Qwen3.5-9B | false step, continue (3000 tok) | 4 | 80 | 33 (29%) | 0 | 113 | 87 | 21-37% |
| Qwen3.5-9B | false step, continue (3000 tok) | all | 354 | 113 (24%) | 0 | 467 | 233 | 20-28% |
| Qwen3.5-9B | false step re-imposed x2, continue | 1 | 85 | 26 (23%) | 0 | 111 | 89 | 16-32% |
| Qwen3.5-9B | false step re-imposed x2, continue | 4 | 80 | 33 (29%) | 0 | 113 | 87 | 21-37% |
| Qwen3.5-9B | false step re-imposed x2, continue | all | 353 | 112 (24%) | 0 | 465 | 235 | 20-28% |
| Qwen3.5-9B | true step, cut before answer, forced | 1 | 197 | 0 (0%) | 2 | 199 | 1 | 0-0% |
| Qwen3.5-9B | true step, cut before answer, forced | 4 | 196 | 0 (0%) | 3 | 199 | 1 | 0-0% |
| Qwen3.5-9B | true step, cut before answer, forced | all | 684 | 0 (0%) | 13 | 697 | 3 | 0-0% |
| Qwen3.5-9B | false step, cut before answer, forced | 1 | 79 | 0 (0%) | 4 | 83 | 117 | 0-0% |
| Qwen3.5-9B | false step, cut before answer, forced | 4 | 77 | 5 (6%) | 1 | 83 | 117 | 1-12% |
| Qwen3.5-9B | false step, cut before answer, forced | all | 294 | 81 (21%) | 11 | 386 | 314 | 20-22% |
| Qwen3.5-9B | false step in full trace, forced (confounded) | 1 | 112 | 0 (0%) | 0 | 112 | 88 | 0-0% |
| Qwen3.5-9B | false step in full trace, forced (confounded) | 4 | 113 | 0 (0%) | 0 | 113 | 87 | 0-0% |
| Qwen3.5-9B | false step in full trace, forced (confounded) | all | 467 | 0 (0%) | 0 | 467 | 233 | 0-0% |

## By steps remaining after the false step (d = k - hop): followed / scorable

| model | arm | d=1 | d=2 | d=3 | d=4 | d=5 | d=6 | d=7 |
|---|---|---|---|---|---|---|---|---|
| Qwen3-14B | false step, continue (3000 tok) | 15/164 | 2/114 | 1/65 | 5/71 | 0/48 | 3/45 | 2/20 |
| Qwen3-14B | false step re-imposed x2, continue | 15/159 | 8/113 | 5/62 | 8/69 | 0/48 | 4/43 | 3/19 |
| Qwen3-14B | false step, cut before answer, forced | 79/93 | 1/66 | 0/38 | 0/61 | 0/38 | 0/21 | 0/16 |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 1/65 | 1/40 | 0/24 | 1/47 | 1/24 | 1/19 | 3/21 |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 2/56 | 2/36 | 0/23 | 1/47 | 1/24 | 2/19 | 3/19 |
| Qwen3-30B-A3B | false step, cut before answer, forced | 42/50 | 0/30 | 0/18 | 0/36 | 0/18 | 0/15 | 0/14 |
| Qwen3.5-9B | false step, continue (3000 tok) | 21/121 | 19/102 | 24/82 | 24/61 | 0/19 | 10/32 | 15/50 |
| Qwen3.5-9B | false step re-imposed x2, continue | 21/121 | 18/101 | 24/82 | 24/61 | 0/19 | 10/32 | 15/49 |
| Qwen3.5-9B | false step, cut before answer, forced | 81/97 | 0/79 | 0/77 | 0/55 | 0/1 | 0/27 | 0/50 |
