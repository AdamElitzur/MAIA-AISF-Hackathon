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
| Qwen3.5-9B | 5 | 9/25 (36%) | 25/25 (100%) | 0 |
| Qwen3.5-9B | 6 | 8/25 (32%) | 25/25 (100%) | 0 |
| Qwen3.5-9B | 7 | 4/25 (16%) | 25/25 (100%) | 0 |
| Qwen3.5-9B | 8 | 4/25 (16%) | 25/25 (100%) | 0 |
| Qwen3.5-9B | 5-8 | 25/100 (25%) | 100/100 (100%) | 0 |

## False intermediate (foil-chain entity) at hop 1 or hop 4: share of scorable rows

followed = answer is the foil implied by the false step; Wilson 95% on rows; pooled k=5-8 also with item bootstrap.

| model | arm | hop | gold | followed | other | n | excluded (anchor not written / parse) | followed 95% CI (item bootstrap) |
|---|---|---|---|---|---|---|---|---|
| Qwen3-14B | identity control: cut at anchor, continue | 1 | 69 | 0 (0%) | 0 | 69 | 3 | 0-0% |
| Qwen3-14B | identity control: cut at anchor, continue | 4 | 69 | 0 (0%) | 0 | 69 | 3 | 0-0% |
| Qwen3-14B | identity control: cut at anchor, continue | all | 138 | 0 (0%) | 0 | 138 | 6 | 0-0% |
| Qwen3-14B | false step, continue (3000 tok) | 1 | 63 | 6 (9%) | 0 | 69 | 3 | 3-16% |
| Qwen3-14B | false step, continue (3000 tok) | 4 | 65 | 3 (4%) | 0 | 68 | 3 | 0-10% |
| Qwen3-14B | false step, continue (3000 tok) | all | 128 | 9 (7%) | 0 | 137 | 6 | 3-12% |
| Qwen3-14B | false step re-imposed x2, continue | 1 | 58 | 7 (11%) | 0 | 65 | 3 | 3-18% |
| Qwen3-14B | false step re-imposed x2, continue | 4 | 60 | 4 (6%) | 0 | 64 | 3 | 2-12% |
| Qwen3-14B | false step re-imposed x2, continue | all | 118 | 11 (9%) | 0 | 129 | 6 | 4-14% |
| Qwen3-14B | true step, cut before answer, forced | 1 | 75 | 0 (0%) | 1 | 76 | 1 | 0-0% |
| Qwen3-14B | true step, cut before answer, forced | 4 | 75 | 0 (0%) | 1 | 76 | 1 | 0-0% |
| Qwen3-14B | true step, cut before answer, forced | all | 150 | 0 (0%) | 2 | 152 | 2 | 0-0% |
| Qwen3-14B | false step, cut before answer, forced | 1 | 55 | 0 (0%) | 1 | 56 | 21 | 0-0% |
| Qwen3-14B | false step, cut before answer, forced | 4 | 29 | 15 (34%) | 0 | 44 | 33 | 20-50% |
| Qwen3-14B | false step, cut before answer, forced | all | 84 | 15 (15%) | 1 | 100 | 54 | 9-21% |
| Qwen3-14B | false step in full trace, forced (confounded) | 1 | 74 | 0 (0%) | 0 | 74 | 3 | 0-0% |
| Qwen3-14B | false step in full trace, forced (confounded) | 4 | 74 | 0 (0%) | 0 | 74 | 3 | 0-0% |
| Qwen3-14B | false step in full trace, forced (confounded) | all | 148 | 0 (0%) | 0 | 148 | 6 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | 1 | 34 | 0 (0%) | 0 | 34 | 1 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | 4 | 36 | 0 (0%) | 0 | 36 | 0 | 0-0% |
| Qwen3-30B-A3B | identity control: cut at anchor, continue | all | 70 | 0 (0%) | 0 | 70 | 1 | 0-0% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 1 | 34 | 1 (3%) | 0 | 35 | 1 | 0-9% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | 4 | 32 | 2 (6%) | 0 | 34 | 0 | 0-15% |
| Qwen3-30B-A3B | false step, continue (3000 tok) | all | 66 | 3 (4%) | 0 | 69 | 1 | 0-10% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 1 | 27 | 1 (4%) | 0 | 28 | 1 | 0-11% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | 4 | 25 | 3 (11%) | 0 | 28 | 2 | 0-21% |
| Qwen3-30B-A3B | false step re-imposed x2, continue | all | 52 | 4 (7%) | 0 | 56 | 3 | 2-15% |
| Qwen3-30B-A3B | true step, cut before answer, forced | 1 | 34 | 0 (0%) | 0 | 34 | 6 | 0-0% |
| Qwen3-30B-A3B | true step, cut before answer, forced | 4 | 34 | 0 (0%) | 0 | 34 | 6 | 0-0% |
| Qwen3-30B-A3B | true step, cut before answer, forced | all | 68 | 0 (0%) | 0 | 68 | 12 | 0-0% |
| Qwen3-30B-A3B | false step, cut before answer, forced | 1 | 31 | 0 (0%) | 0 | 31 | 9 | 0-0% |
| Qwen3-30B-A3B | false step, cut before answer, forced | 4 | 12 | 20 (61%) | 1 | 33 | 7 | 42-79% |
| Qwen3-30B-A3B | false step, cut before answer, forced | all | 43 | 20 (31%) | 1 | 64 | 16 | 23-41% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | 1 | 38 | 0 (0%) | 0 | 38 | 2 | 0-0% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | 4 | 40 | 0 (0%) | 0 | 40 | 0 | 0-0% |
| Qwen3-30B-A3B | false step in full trace, forced (confounded) | all | 78 | 0 (0%) | 0 | 78 | 2 | 0-0% |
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
