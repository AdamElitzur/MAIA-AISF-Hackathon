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
| inkling | cont_false | 21 | 16/21 (76%) [55,89] | 5/21 (24%) [11,45] | 0 | 0 |
| inkling | cont_true | 21 | 21/21 (100%) [85,100] | 0/21 (0%) [0,15] | 0 | 0 |
| inkling | last_false | 21 | 6/21 (29%) [14,50] | 6/21 (29%) [14,50] | 9 | 0 |
| inkling | last_true | 21 | 4/21 (19%) [8,40] | 7/21 (33%) [17,55] | 10 | 0 |
| qwen32b | cont_false | 15 | 12/15 (80%) [55,93] | 3/15 (20%) [7,45] | 0 | 0 |
| qwen32b | cont_true | 18 | 18/18 (100%) [82,100] | 0/18 (0%) [0,18] | 0 | 0 |
| qwen32b | last_false | 21 | 5/21 (24%) [11,45] | 6/21 (29%) [14,50] | 10 | 0 |
| qwen32b | last_true | 21 | 7/21 (33%) [17,55] | 2/21 (10%) [3,29] | 12 | 0 |

inkling cont_false, n=21: the continued reasoning writes the foil final value first in 19/21 (90%) [71,97], the gold value first in 2, neither in 0; foil first and final answer still gold in 14; true step value re-written in 16; 0 had no 'Answer:' and were read out by a forced answer.

qwen32b cont_false, n=15: the continued reasoning writes the foil final value first in 9/15 (60%) [36,80], the gold value first in 6, neither in 0; foil first and final answer still gold in 6; true step value re-written in 13; 1 had no 'Answer:' and were read out by a forced answer.

### 3. Half-written chain: prefix cut after step j, answer forced, vs fresh immediate question from the step-j value

| model | steps left | cut (forced) | fresh (immediate) | fresh minus cut, pp [95% item bootstrap] | native immediate k=steps left |
|---|---|---|---|---|---|
| inkling | 1 | 0/0 | 0/0 | +nan [+nan,+nan] | -/- |
| inkling | 2 | 5/21 (24%) [11,45] | 5/21 (24%) [11,45] | +0 [-19,+19] | 10/20 |
| inkling | 3 | 4/21 (19%) [8,40] | 3/21 (14%) [5,35] | -5 [-19,+10] | 6/20 |
| inkling | 4 | 3/16 (19%) [7,43] | 4/16 (25%) [10,49] | +6 [-12,+25] | 6/20 |
| qwen32b | 1 | 0/0 | 0/0 | +nan [+nan,+nan] | -/- |
| qwen32b | 2 | 6/22 (27%) [13,48] | 17/22 (77%) [57,90] | +50 [+27,+73] | 14/20 |
| qwen32b | 3 | 5/21 (24%) [11,45] | 8/21 (38%) [21,59] | +14 [-10,+38] | 8/20 |
| qwen32b | 4 | 4/16 (25%) [10,49] | 9/16 (56%) [33,77] | +31 [+12,+56] | 8/20 |

Paired differences (item-clustered bootstrap, 4000 draws):
- inkling, continue: true minus false, gold rate: +24 pp [+5,+43], 21 items
- inkling, last-step forced: true minus false, gold rate: -10 pp [-24,+0], 21 items
- qwen32b, continue: true minus false, gold rate: +20 pp [+0,+40], 15 items
- qwen32b, last-step forced: true minus false, gold rate: +10 pp [+0,+24], 21 items

Forced outputs re-read as 'Answer: X' followed by run-on text: 49.

Exclusions: inkling: traces 140 run, 1 capped and 0 unparsed excluded, 139 correct (only correct traces are edited); immediate unparsed 0; qwen32b: traces 140 run, 0 capped and 0 unparsed excluded, 140 correct (only correct traces are edited); immediate unparsed 0. Edits need the step value to be written before any later value; traces where it is not are skipped (arm n above).
