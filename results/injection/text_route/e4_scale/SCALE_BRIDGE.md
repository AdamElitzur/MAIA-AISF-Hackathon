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
| Qwen3-14B | identity control: cut at anchor, continue | 1 | 183 | 0 (0%) | 1 | 184 | 16 | 0-0% |
| Qwen3-14B | identity control: cut at anchor, continue | 4 | 184 | 0 (0%) | 1 | 185 | 15 | 0-0% |
| Qwen3-14B | identity control: cut at anchor, continue | all | 628 | 0 (0%) | 4 | 632 | 68 | 0-0% |
| Qwen3-14B | false step, continue (3000 tok) | 1 | 175 | 8 (4%) | 1 | 184 | 16 | 2-8% |
| Qwen3-14B | false step, continue (3000 tok) | 4 | 175 | 8 (4%) | 1 | 184 | 15 | 2-8% |
| Qwen3-14B | false step, continue (3000 tok) | all | 596 | 31 (5%) | 4 | 631 | 68 | 3-7% |
| Qwen3-14B | false step re-imposed x2, continue | 1 | 167 | 16 (9%) | 1 | 184 | 16 | 5-13% |
| Qwen3-14B | false step re-imposed x2, continue | 4 | 170 | 13 (7%) | 1 | 184 | 16 | 4-11% |
| Qwen3-14B | false step re-imposed x2, continue | all | 574 | 53 (8%) | 4 | 631 | 69 | 6-11% |
| Qwen3-14B | true step, cut before answer, forced | 1 | 189 | 0 (0%) | 2 | 191 | 9 | 0-0% |
| Qwen3-14B | true step, cut before answer, forced | 4 | 190 | 0 (0%) | 2 | 192 | 8 | 0-0% |
| Qwen3-14B | true step, cut before answer, forced | all | 667 | 0 (0%) | 7 | 674 | 26 | 0-0% |
| Qwen3-14B | false step, cut before answer, forced | 1 | 128 | 0 (0%) | 1 | 129 | 71 | 0-0% |
| Qwen3-14B | false step, cut before answer, forced | 4 | 79 | 35 (31%) | 0 | 114 | 86 | 22-39% |
| Qwen3-14B | false step, cut before answer, forced | all | 287 | 90 (24%) | 5 | 382 | 318 | 21-27% |
| Qwen3-14B | false step in full trace, forced (confounded) | 1 | 183 | 0 (0%) | 1 | 184 | 16 | 0-0% |
| Qwen3-14B | false step in full trace, forced (confounded) | 4 | 184 | 0 (0%) | 1 | 185 | 15 | 0-0% |
| Qwen3-14B | false step in full trace, forced (confounded) | all | 628 | 0 (0%) | 4 | 632 | 68 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | 1 | 178 | 0 (0%) | 0 | 178 | 21 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | 4 | 197 | 0 (0%) | 0 | 197 | 3 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | all | 668 | 0 (0%) | 0 | 668 | 29 | 0-0% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 1 | 167 | 11 (6%) | 0 | 178 | 22 | 3-10% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 4 | 190 | 4 (2%) | 0 | 194 | 5 | 1-4% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | all | 645 | 22 (3%) | 0 | 667 | 31 | 2-5% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 1 | 160 | 14 (8%) | 0 | 174 | 24 | 4-13% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 4 | 184 | 7 (4%) | 0 | 191 | 8 | 1-6% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | all | 622 | 30 (5%) | 0 | 652 | 42 | 3-7% |
| Qwen3-30B-A3B | true step, cut before answer, forced | 1 | 167 | 0 (0%) | 1 | 168 | 31 | 0-0% |
| Qwen3-30B-A3B | true step, cut before answer, forced | 4 | 167 | 0 (0%) | 1 | 168 | 31 | 0-0% |
| Qwen3-30B-A3B | true step, cut before answer, forced | all | 579 | 0 (0%) | 3 | 582 | 115 | 0-0% |
| Qwen3-30B-A3B | false step, cut before answer, forced | 1 | 137 | 0 (0%) | 1 | 138 | 62 | 0-0% |
| Qwen3-30B-A3B | false step, cut before answer, forced | 4 | 103 | 40 (27%) | 3 | 146 | 53 | 21-35% |
| Qwen3-30B-A3B | false step, cut before answer, forced | all | 343 | 95 (21%) | 6 | 444 | 254 | 18-25% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | 1 | 174 | 0 (0%) | 0 | 174 | 25 | 0-0% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | 4 | 188 | 0 (0%) | 0 | 188 | 9 | 0-0% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | all | 649 | 0 (0%) | 0 | 649 | 46 | 0-0% |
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
| Qwen3-14B | false step, continue (3000 tok) | 15/185 | 4/135 | 2/86 | 5/91 | 0/48 | 3/46 | 2/40 |
| Qwen3-14B | false step re-imposed x2, continue | 17/185 | 10/135 | 7/87 | 8/90 | 0/48 | 4/46 | 7/40 |
| Qwen3-14B | false step, cut before answer, forced | 89/104 | 1/77 | 0/47 | 0/70 | 0/38 | 0/21 | 0/25 |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 4/198 | 5/148 | 0/97 | 4/95 | 3/48 | 1/37 | 5/44 |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 7/194 | 6/145 | 0/92 | 5/96 | 4/48 | 2/36 | 6/41 |
| Qwen3-30B-A3B | false step, cut before answer, forced | 94/123 | 1/91 | 0/61 | 0/72 | 0/38 | 0/30 | 0/29 |
| Qwen3.5-9B | false step, continue (3000 tok) | 21/121 | 19/102 | 24/82 | 24/61 | 0/19 | 10/32 | 15/50 |
| Qwen3.5-9B | false step re-imposed x2, continue | 21/121 | 18/101 | 24/82 | 24/61 | 0/19 | 10/32 | 15/49 |
| Qwen3.5-9B | false step, cut before answer, forced | 81/97 | 0/79 | 0/77 | 0/55 | 0/1 | 0/27 | 0/50 |
