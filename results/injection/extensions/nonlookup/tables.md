### 1. Necessity: immediate answer vs full reasoning (correct/n, 95% Wilson)

| model | arm | k=2 | k=3 | k=4 | k=5 | k=6 | k=7 | k=8 | k=4-8 |
|---|---|---|---|---|---|---|---|---|---|
| inkling | immediate | 10/20 | 6/20 | 6/20 | 5/20 | 6/20 | 8/20 | 5/20 | 30/100 (30%) [22,40] |
| inkling | reasoning | 20/20 | 20/20 | 20/20 | 19/19 | 20/20 | 20/20 | 20/20 | 99/99 (100%) [96,100] |
| qwen32b | immediate | 14/20 | 8/20 | 8/20 | 6/20 | 9/20 | 7/20 | 7/20 | 37/100 (37%) [28,47] |
| qwen32b | reasoning | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 100/100 (100%) [96,100] |

### 2. False step (edits of correct traces; outcome of the final answer)

| model | arm | n | final answer gold | final answer foil | other | unparsed |
|---|---|---|---|---|---|---|
| inkling | cont_false | 119 | 99/119 (83%) [75,89] | 20/119 (17%) [11,25] | 0 | 0 |
| inkling | cont_true | 119 | 119/119 (100%) [97,100] | 0/119 (0%) [0,3] | 0 | 0 |
| inkling | last_false | 139 | 36/139 (26%) [19,34] | 43/139 (31%) [24,39] | 60 | 0 |
| inkling | last_true | 139 | 44/139 (32%) [25,40] | 41/139 (29%) [23,38] | 54 | 0 |
| inkling | final_false | 139 | 0/139 (0%) [0,3] | 139/139 (100%) [97,100] | 0 | 0 |
| inkling | final_true | 139 | 139/139 (100%) [97,100] | 0/139 (0%) [0,3] | 0 | 0 |
| qwen32b | cont_false | 116 | 107/116 (92%) [86,96] | 9/116 (8%) [4,14] | 0 | 0 |
| qwen32b | cont_true | 116 | 115/116 (99%) [95,100] | 0/116 (0%) [0,3] | 1 | 0 |
| qwen32b | last_false | 135 | 51/135 (38%) [30,46] | 39/135 (29%) [22,37] | 43 | 2 |
| qwen32b | last_true | 135 | 57/135 (42%) [34,51] | 30/135 (22%) [16,30] | 45 | 3 |
| qwen32b | final_false | 140 | 2/140 (1%) [0,5] | 137/140 (98%) [94,99] | 1 | 0 |
| qwen32b | final_true | 140 | 139/140 (99%) [96,100] | 0/140 (0%) [0,3] | 1 | 0 |

inkling cont_false, n=119: the continued reasoning writes the foil final value first in 81/119 (68%) [59,76], the gold value first in 38, neither in 0; foil first and final answer still gold in 61; true step value re-written in 99; 0 had no 'Answer:' and were read out by a forced answer.

qwen32b cont_false, n=116: the continued reasoning writes the foil final value first in 50/116 (43%) [34,52], the gold value first in 66, neither in 0; foil first and final answer still gold in 41; true step value re-written in 111; 2 had no 'Answer:' and were read out by a forced answer.

### 3. Half-written chain: prefix cut after step j, answer forced, vs fresh immediate question from the step-j value

| model | steps left | cut (forced) | fresh (immediate) | fresh minus cut, pp [95% item bootstrap] | native immediate k=steps left |
|---|---|---|---|---|---|
| inkling | 1 | 44/139 (32%) [25,40] | 98/139 (71%) [62,77] | +39 [+29,+48] | -/- |
| inkling | 2 | 33/119 (28%) [20,36] | 45/119 (38%) [30,47] | +10 [+0,+20] | 10/20 |
| inkling | 3 | 25/99 (25%) [18,35] | 26/99 (26%) [19,36] | +1 [-9,+11] | 6/20 |
| inkling | 4 | 23/79 (29%) [20,40] | 26/79 (33%) [24,44] | +4 [-5,+14] | 6/20 |
| qwen32b | 1 | 57/135 (42%) [34,51] | 128/135 (95%) [90,97] | +53 [+44,+61] | -/- |
| qwen32b | 2 | 46/117 (39%) [31,48] | 89/117 (76%) [68,83] | +37 [+26,+46] | 14/20 |
| qwen32b | 3 | 33/97 (34%) [25,44] | 41/97 (42%) [33,52] | +8 [-3,+20] | 8/20 |
| qwen32b | 4 | 21/77 (27%) [19,38] | 33/77 (43%) [32,54] | +16 [+4,+27] | 8/20 |

Paired differences (item-clustered bootstrap, 4000 draws):
- inkling, continue: true minus false, gold rate: +17 pp [+10,+24], 119 items
- inkling, last-step forced: true minus false, gold rate: +6 pp [-3,+15], 139 items
- inkling, final-value forced: true minus false, gold rate: +100 pp [+100,+100], 139 items
- qwen32b, continue: true minus false, gold rate: +7 pp [+2,+12], 116 items
- qwen32b, last-step forced: true minus false, gold rate: +4 pp [-3,+12], 135 items
- qwen32b, final-value forced: true minus false, gold rate: +98 pp [+95,+100], 140 items

Forced outputs re-read as 'Answer: X' followed by run-on text: 554.

Exclusions: inkling: traces 140 run, 1 capped and 0 unparsed excluded, 139 correct (only correct traces are edited); immediate unparsed 0; qwen32b: traces 140 run, 0 capped and 0 unparsed excluded, 140 correct (only correct traces are edited); immediate unparsed 0. Edits need the step value to be written before any later value; traces where it is not are skipped (arm n above).
