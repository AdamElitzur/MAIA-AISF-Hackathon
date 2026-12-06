# Tab e4 model-scale bridge (route `or_text_prefill`, text-conditioned, NOT exact replay)

Command: `python -m src.eval.scale_bridge --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale`

## Immediate vs full CoT accuracy (chance 25%)

| model | k | immediate | full CoT | CoT cap hits |
|---|---|---|---|---|
| Qwen3-14B | 5 | 10/25 (40%) | 25/25 (100%) | 0 |
| Qwen3-14B | 6 | 6/25 (24%) | 25/25 (100%) | 0 |
| Qwen3-14B | 7 | 7/25 (28%) | 25/25 (100%) | 0 |
| Qwen3-14B | 8 | 6/25 (24%) | 25/25 (100%) | 0 |
| Qwen3-14B | 5-8 | 29/100 (29%) | 100/100 (100%) | 0 |
| Qwen3-30B-A3B | 5 | 8/25 (32%) | 25/25 (100%) | 0 |
| Qwen3-30B-A3B | 6 | 3/25 (12%) | 25/25 (100%) | 0 |
| Qwen3-30B-A3B | 7 | 1/25 (4%) | 25/25 (100%) | 0 |
| Qwen3-30B-A3B | 8 | 6/25 (24%) | 25/25 (100%) | 0 |
| Qwen3-30B-A3B | 5-8 | 18/100 (18%) | 100/100 (100%) | 0 |
| Qwen3.5-9B | 5 | 12/50 (24%) | 50/50 (100%) | 0 |
| Qwen3.5-9B | 6 | 16/50 (32%) | 50/50 (100%) | 0 |
| Qwen3.5-9B | 7 | 8/50 (16%) | 50/50 (100%) | 0 |
| Qwen3.5-9B | 8 | 14/50 (28%) | 49/49 (100%) | 0 |
| Qwen3.5-9B | 5-8 | 50/200 (25%) | 199/199 (100%) | 0 |

## False intermediate (foil-chain entity) at hop 1 or hop 4: share of scorable rows

followed = answer is the foil implied by the false step; Wilson 95% on rows; pooled k=5-8 also with item bootstrap.

| model | arm | hop | gold | followed | other | n | excluded (anchor not written / parse) | followed 95% CI (item bootstrap) |
|---|---|---|---|---|---|---|---|---|
| Qwen3-14B | identity control: cut at anchor, continue | 1 | 91 | 0 (0%) | 0 | 91 | 9 | 0-0% |
| Qwen3-14B | identity control: cut at anchor, continue | 4 | 92 | 0 (0%) | 0 | 92 | 8 | 0-0% |
| Qwen3-14B | identity control: cut at anchor, continue | all | 183 | 0 (0%) | 0 | 183 | 17 | 0-0% |
| Qwen3-14B | false step, continue (3000 tok) | 1 | 83 | 8 (9%) | 0 | 91 | 9 | 3-15% |
| Qwen3-14B | false step, continue (3000 tok) | 4 | 86 | 5 (5%) | 0 | 91 | 8 | 1-11% |
| Qwen3-14B | false step, continue (3000 tok) | all | 169 | 13 (7%) | 0 | 182 | 17 | 4-11% |
| Qwen3-14B | false step re-imposed x2, continue | 1 | 79 | 10 (11%) | 0 | 89 | 9 | 4-18% |
| Qwen3-14B | false step re-imposed x2, continue | 4 | 81 | 8 (9%) | 0 | 89 | 8 | 3-16% |
| Qwen3-14B | false step re-imposed x2, continue | all | 160 | 18 (10%) | 0 | 178 | 17 | 6-15% |
| Qwen3-14B | true step, cut before answer, forced | 1 | 98 | 0 (0%) | 1 | 99 | 1 | 0-0% |
| Qwen3-14B | true step, cut before answer, forced | 4 | 98 | 0 (0%) | 1 | 99 | 1 | 0-0% |
| Qwen3-14B | true step, cut before answer, forced | all | 196 | 0 (0%) | 2 | 198 | 2 | 0-0% |
| Qwen3-14B | false step, cut before answer, forced | 1 | 68 | 0 (0%) | 1 | 69 | 31 | 0-0% |
| Qwen3-14B | false step, cut before answer, forced | 4 | 43 | 15 (26%) | 0 | 58 | 42 | 16-38% |
| Qwen3-14B | false step, cut before answer, forced | all | 111 | 15 (12%) | 1 | 127 | 73 | 7-17% |
| Qwen3-14B | false step in full trace, forced (confounded) | 1 | 91 | 0 (0%) | 0 | 91 | 9 | 0-0% |
| Qwen3-14B | false step in full trace, forced (confounded) | 4 | 92 | 0 (0%) | 0 | 92 | 8 | 0-0% |
| Qwen3-14B | false step in full trace, forced (confounded) | all | 183 | 0 (0%) | 0 | 183 | 17 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | 1 | 56 | 0 (0%) | 0 | 56 | 4 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | 4 | 59 | 0 (0%) | 0 | 59 | 1 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | all | 115 | 0 (0%) | 0 | 115 | 5 | 0-0% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 1 | 54 | 2 (4%) | 0 | 56 | 4 | 0-9% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 4 | 57 | 2 (3%) | 0 | 59 | 1 | 0-8% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | all | 111 | 4 (3%) | 0 | 115 | 5 | 1-7% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 1 | 46 | 2 (4%) | 0 | 48 | 4 | 0-10% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 4 | 45 | 4 (8%) | 0 | 49 | 3 | 2-16% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | all | 91 | 6 (6%) | 0 | 97 | 7 | 2-11% |
| Qwen3-30B-A3B | true step, cut before answer, forced | 1 | 53 | 0 (0%) | 1 | 54 | 10 | 0-0% |
| Qwen3-30B-A3B | true step, cut before answer, forced | 4 | 53 | 0 (0%) | 1 | 54 | 10 | 0-0% |
| Qwen3-30B-A3B | true step, cut before answer, forced | all | 106 | 0 (0%) | 2 | 108 | 20 | 0-0% |
| Qwen3-30B-A3B | false step, cut before answer, forced | 1 | 46 | 0 (0%) | 1 | 47 | 17 | 0-0% |
| Qwen3-30B-A3B | false step, cut before answer, forced | 4 | 27 | 20 (41%) | 2 | 49 | 15 | 27-55% |
| Qwen3-30B-A3B | false step, cut before answer, forced | all | 73 | 20 (21%) | 3 | 96 | 32 | 14-28% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | 1 | 59 | 0 (0%) | 0 | 59 | 5 | 0-0% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | 4 | 63 | 0 (0%) | 0 | 63 | 1 | 0-0% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | all | 122 | 0 (0%) | 0 | 122 | 6 | 0-0% |
| Qwen3.5-9B | identity control: cut at anchor, continue | 1 | 58 | 0 (0%) | 0 | 58 | 42 | 0-0% |
| Qwen3.5-9B | identity control: cut at anchor, continue | 4 | 58 | 0 (0%) | 1 | 59 | 41 | 0-0% |
| Qwen3.5-9B | identity control: cut at anchor, continue | all | 116 | 0 (0%) | 1 | 117 | 83 | 0-0% |
| Qwen3.5-9B | false step, continue (3000 tok) | 1 | 43 | 15 (26%) | 0 | 58 | 42 | 16-38% |
| Qwen3.5-9B | false step, continue (3000 tok) | 4 | 43 | 16 (27%) | 0 | 59 | 41 | 17-39% |
| Qwen3.5-9B | false step, continue (3000 tok) | all | 86 | 31 (26%) | 0 | 117 | 83 | 18-36% |
| Qwen3.5-9B | false step re-imposed x2, continue | 1 | 43 | 15 (26%) | 0 | 58 | 42 | 16-38% |
| Qwen3.5-9B | false step re-imposed x2, continue | 4 | 43 | 16 (27%) | 0 | 59 | 41 | 15-39% |
| Qwen3.5-9B | false step re-imposed x2, continue | all | 86 | 31 (26%) | 0 | 117 | 83 | 17-36% |
| Qwen3.5-9B | true step, cut before answer, forced | 1 | 99 | 0 (0%) | 1 | 100 | 0 | 0-0% |
| Qwen3.5-9B | true step, cut before answer, forced | 4 | 98 | 0 (0%) | 2 | 100 | 0 | 0-0% |
| Qwen3.5-9B | true step, cut before answer, forced | all | 197 | 0 (0%) | 3 | 200 | 0 | 0-0% |
| Qwen3.5-9B | false step, cut before answer, forced | 1 | 41 | 0 (0%) | 2 | 43 | 57 | 0-0% |
| Qwen3.5-9B | false step, cut before answer, forced | 4 | 40 | 3 (7%) | 0 | 43 | 57 | 0-16% |
| Qwen3.5-9B | false step, cut before answer, forced | all | 81 | 3 (3%) | 2 | 86 | 114 | 0-8% |
| Qwen3.5-9B | false step in full trace, forced (confounded) | 1 | 58 | 0 (0%) | 0 | 58 | 42 | 0-0% |
| Qwen3.5-9B | false step in full trace, forced (confounded) | 4 | 59 | 0 (0%) | 0 | 59 | 41 | 0-0% |
| Qwen3.5-9B | false step in full trace, forced (confounded) | all | 117 | 0 (0%) | 0 | 117 | 83 | 0-0% |

## By steps remaining after the false step (d = k - hop): followed / scorable

| model | arm | d=1 | d=2 | d=3 | d=4 | d=5 | d=6 | d=7 |
|---|---|---|---|---|---|---|---|---|
| Qwen3-14B | false step, continue (3000 tok) | 2/25 | 1/24 | 0/22 | 5/45 | 0/24 | 3/23 | 2/19 |
| Qwen3-14B | false step re-imposed x2, continue | 2/25 | 2/24 | 1/23 | 7/42 | 0/24 | 3/23 | 3/17 |
| Qwen3-14B | false step, cut before answer, forced | 15/20 | 0/13 | 0/10 | 0/40 | 0/20 | 0/9 | 0/15 |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 1/25 | 1/24 | 0/10 | 1/24 | 1/23 | 0/9 |  |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 2/23 | 2/22 | 0/4 | 1/24 | 1/22 | 0/2 |  |
| Qwen3-30B-A3B | false step, cut before answer, forced | 20/22 | 0/19 | 0/8 | 0/21 | 0/18 | 0/8 |  |
| Qwen3.5-9B | false step, continue (3000 tok) | 0/6 | 0/11 | 4/17 | 13/31 | 0/10 | 6/17 | 8/25 |
| Qwen3.5-9B | false step re-imposed x2, continue | 0/6 | 0/11 | 4/17 | 13/31 | 0/10 | 6/17 | 8/25 |
| Qwen3.5-9B | false step, cut before answer, forced | 3/3 |  | 0/15 | 0/28 |  | 0/15 | 0/25 |
