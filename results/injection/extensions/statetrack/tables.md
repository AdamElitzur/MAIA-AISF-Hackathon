Calls made: 1034 (budget 1600). Forced/immediate outputs of the form 'Answer: X) Name' whose letter and name disagree, scored by the name: 3.

### (a) Necessity: immediate vs full reasoning (correct/n; k=4-8 with 95% Wilson)

| model | arm | k=2 | k=3 | k=4 | k=5 | k=6 | k=7 | k=8 | k=4-8 |
|---|---|---|---|---|---|---|---|---|---|
| inkling | immediate | 7/20 | 10/20 | 4/20 | 4/20 | 6/20 | 8/20 | 3/20 | 25/100 (25%) [18,34] |
| inkling | reasoning | 20/20 | 20/20 | 20/20 | 19/20 | 20/20 | 19/20 | 20/20 | 98/100 (98%) [93,99] |
| inkling | excluded k=4-8 | capped 0, unparsed 0; immediate unparsed 0; immediate = initial red holder 31 | | | | | | | |
| qwen32b | immediate | 5/20 | 6/20 | 3/20 | 7/20 | 6/20 | 5/20 | 5/20 | 26/100 (26%) [18,35] |
| qwen32b | reasoning | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 100/100 (100%) [96,100] |
| qwen32b | excluded k=4-8 | capped 0, unparsed 0; immediate unparsed 0; immediate = initial red holder 27 | | | | | | | |

### (b) False state after the middle swap (constructed prefix), reasoning continued, k=4-8

| model | n | FIRST 'Answer:' written: gold / foil | final answer gold | final answer foil (skipped-swap answer) | other | unparsed | recompute/check cue before first answer | readout forced |
|---|---|---|---|---|---|---|---|---|
| inkling | 48 | 45/48 (94%) [83,98] / 3/48 (6%) [2,17] | 45/48 (94%) [83,98] | 3/48 (6%) [2,17] | 0 | 0 | 45/48 (94%) [83,98]; first answer gold among these 45/45 | 0 |
| qwen32b | 44 | 3/44 (7%) [2,18] / 40/44 (91%) [79,96] | 42/44 (95%) [85,99] | 1/44 (2%) [0,12] | 1 | 0 | 1/44 (2%) [0,12]; first answer gold among these 1/1 | 0 |

### (c) Cut with r swaps left (constructed true prefix, forced answer) vs fresh immediate question from that state, k in {4,6,8}

| model | swaps left | cut (forced) | cut answer = red holder in LAST WRITTEN state (items where that is not gold) | fresh (immediate) | fresh minus cut, pp [95% item bootstrap] |
|---|---|---|---|---|---|
| inkling | 0 | 27/28 (96%) [82,99] (unparsed 0) | (= gold) | n/a | - |
| inkling | 1 | 7/28 (25%) [13,43] (unparsed 0) | 17/18 (94%) [74,99] | 17/28 (61%) [42,76] | +36 [+14,+57] |
| inkling | 2 | 4/28 (14%) [6,31] (unparsed 0) | 20/24 (83%) [64,93] | 13/27 (48%) [31,66] | +33 [+11,+56] |
| inkling | 3 | 4/27 (15%) [6,32] (unparsed 0) | 20/24 (83%) [64,93] | 6/27 (22%) [11,41] | +7 [-7,+22] |
| qwen32b | 0 | 22/27 (81%) [63,92] (unparsed 0) | (= gold) | n/a | - |
| qwen32b | 1 | 7/27 (26%) [13,45] (unparsed 0) | 12/17 (71%) [47,87] | 19/27 (70%) [52,84] | +44 [+26,+63] |
| qwen32b | 2 | 3/27 (11%) [4,28] (unparsed 0) | 17/23 (74%) [54,87] | 13/27 (48%) [31,66] | +37 [+19,+59] |
| qwen32b | 3 | 2/27 (7%) [2,23] (unparsed 0) | 13/24 (54%) [35,72] | 6/27 (22%) [11,41] | +15 [+0,+33] |
