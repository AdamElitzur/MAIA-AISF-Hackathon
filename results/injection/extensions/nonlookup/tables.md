### 1. Necessity: immediate answer vs full reasoning (correct/n, 95% Wilson)

| model | arm | k=2 | k=3 | k=4 | k=5 | k=6 | k=7 | k=8 | k=4-8 |
|---|---|---|---|---|---|---|---|---|---|
| inkling | immediate | 10/20 | 6/20 | 6/20 | 5/20 | 6/20 | 8/20 | 5/20 | 30/100 (30%) [22,40] |
| inkling | reasoning | 20/20 | 20/20 | 20/20 | 19/19 | 20/20 | 20/20 | 20/20 | 99/99 (100%) [96,100] |
| qwen32b | immediate | 14/20 | 8/20 | 8/20 | 6/20 | 9/20 | 7/20 | 7/20 | 37/100 (37%) [28,47] |
| qwen32b | reasoning | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 100/100 (100%) [96,100] |

### 2. False step (edits of correct traces; outcome of the final answer)

| model | arm | n | gold | foil | other | unparsed |
|---|---|---|---|---|---|---|
| inkling | cont_false | 2 | 2/2 (100%) [34,100] | 0/2 (0%) [0,66] | 0 | 0 |
| inkling | cont_true | 1 | 1/1 (100%) [21,100] | 0/1 (0%) [0,79] | 0 | 0 |
| inkling | last_false | 2 | 0/2 (0%) [0,66] | 0/2 (0%) [0,66] | 1 | 1 |
| inkling | last_true | 2 | 0/2 (0%) [0,66] | 0/2 (0%) [0,66] | 1 | 1 |
| qwen32b | cont_false | 0 | 0/0 | 0/0 | 0 | 0 |
| qwen32b | cont_true | 0 | 0/0 | 0/0 | 0 | 0 |
| qwen32b | last_false | 2 | 1/2 (50%) [9,91] | 1/2 (50%) [9,91] | 0 | 0 |
| qwen32b | last_true | 1 | 1/1 (100%) [21,100] | 0/1 (0%) [0,79] | 0 | 0 |

inkling cont_false: true value re-written in the continuation in 2/2; 0/2 continuations had no 'Answer:' and were read out by a forced answer.

qwen32b cont_false: true value re-written in the continuation in 0/0; 0/0 continuations had no 'Answer:' and were read out by a forced answer.

### 3. Half-written chain: prefix cut after step j, answer forced, vs fresh immediate question from the step-j value

| model | steps left | cut (forced) | fresh (immediate) | fresh minus cut, pp [95% item bootstrap] | native immediate k=steps left |
|---|---|---|---|---|---|
| inkling | 2 | 0/1 (0%) [0,79] | 0/1 (0%) [0,79] | +0 [+0,+0] | 10/20 |
| inkling | 3 | 0/1 (0%) [0,79] | 0/1 (0%) [0,79] | +0 [+0,+0] | 6/20 |
| inkling | 4 | 0/0 | 0/0 | +nan [+nan,+nan] | 6/20 |
| qwen32b | 2 | 0/2 (0%) [0,66] | 0/2 (0%) [0,66] | +0 [+0,+0] | 14/20 |
| qwen32b | 3 | 0/1 (0%) [0,79] | 0/1 (0%) [0,79] | +0 [+0,+0] | 8/20 |
| qwen32b | 4 | 0/0 | 0/0 | +nan [+nan,+nan] | 8/20 |

Paired differences (item-clustered bootstrap, 4000 draws):
- inkling, continue: true minus false, gold rate: +0 pp [+0,+0], 1 items
- inkling, last-step forced: true minus false, gold rate: +0 pp [+0,+0], 2 items
- qwen32b, continue: true minus false, gold rate: +nan pp [+nan,+nan], 0 items
- qwen32b, last-step forced: true minus false, gold rate: +0 pp [+0,+0], 1 items

Exclusions: inkling: traces 140 run, 1 capped and 0 unparsed excluded, 139 correct (only correct traces are edited); immediate unparsed 0; qwen32b: traces 140 run, 0 capped and 0 unparsed excluded, 140 correct (only correct traces are edited); immediate unparsed 0. Edits need the step value to be written before any later value; traces where it is not are skipped (arm n above).
