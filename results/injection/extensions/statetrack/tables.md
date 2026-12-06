Calls made: 1558 (budget 1600). Forced/immediate outputs of the form 'Answer: X) Name' whose letter and name disagree, scored by the name: 3.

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
| inkling | 100 | 82/100 (82%) [73,88] / 18/100 (18%) [12,27] | 82/100 (82%) [73,88] | 18/100 (18%) [12,27] | 0 | 0 | 82/100 (82%) [73,88]; first answer gold among these 82/82 | 0 |
| qwen32b | 100 | 3/100 (3%) [1,8] / 94/100 (94%) [88,97] | 90/100 (90%) [83,94] | 7/100 (7%) [3,14] | 3 | 0 | 1/100 (1%) [0,5]; first answer gold among these 1/1 | 0 |

### (c) Cut with r swaps left (constructed true prefix, forced answer) vs fresh immediate question from that state, k in {4,6,8}

| model | swaps left | cut (forced) | cut answer = red holder in LAST WRITTEN state (items where that is not gold) | fresh (immediate) | fresh minus cut, pp [95% item bootstrap] |
|---|---|---|---|---|---|
| inkling | 0 | 56/57 (98%) [91,100] (unparsed 0) | (= gold) | n/a | - |
| inkling | 1 | 22/57 (39%) [27,52] (unparsed 0) | 30/31 (97%) [84,99] | 40/57 (70%) [57,80] | +32 [+16,+47] |
| inkling | 2 | 8/57 (14%) [7,25] (unparsed 0) | 44/49 (90%) [78,96] | 22/57 (39%) [27,52] | +25 [+12,+37] |
| inkling | 3 | 8/57 (14%) [7,25] (unparsed 0) | 44/50 (88%) [76,94] | 14/57 (25%) [15,37] | +11 [-2,+23] |
| qwen32b | 0 | 43/57 (75%) [63,85] (unparsed 0) | (= gold) | n/a | - |
| qwen32b | 1 | 23/57 (40%) [29,53] (unparsed 0) | 18/31 (58%) [41,74] | 44/57 (77%) [65,86] | +37 [+25,+49] |
| qwen32b | 2 | 9/57 (16%) [9,27] (unparsed 0) | 34/49 (69%) [55,80] | 26/57 (46%) [33,58] | +30 [+16,+44] |
| qwen32b | 3 | 10/57 (18%) [10,29] (unparsed 0) | 30/50 (60%) [46,72] | 18/57 (32%) [21,44] | +14 [+0,+28] |
