Calls made: 820 (budget 1600)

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

| model | n | gold | foil (skipped-swap answer) | other | unparsed | visible recompute/check | readout forced |
|---|---|---|---|---|---|---|---|
| inkling | 17 | 16/17 (94%) [73,99] | 1/17 (6%) [1,27] | 0 | 0 | 16/17 (94%) [73,99]; gold among these 16/16 | 0 |
| qwen32b | 12 | 11/12 (92%) [65,99] | 1/12 (8%) [1,35] | 0 | 0 | 11/12 (92%) [65,99]; gold among these 11/11 | 0 |

### (c) Cut with r swaps left (constructed true prefix, forced answer) vs fresh immediate question from that state, k in {4,6,8}

| model | swaps left | cut (forced) | fresh (immediate) | fresh minus cut, pp [95% item bootstrap] |
|---|---|---|---|---|
| inkling | 0 | 16/17 (94%) [73,99] (unparsed 0) | n/a | - |
| inkling | 1 | 4/17 (24%) [10,47] (unparsed 0) | 9/17 (53%) [31,74] | +29 [+0,+59] |
| inkling | 2 | 4/17 (24%) [10,47] (unparsed 0) | 10/17 (59%) [36,78] | +35 [+6,+65] |
| inkling | 3 | 4/17 (24%) [10,47] (unparsed 0) | 5/17 (29%) [13,53] | +6 [-12,+24] |
| qwen32b | 0 | 10/16 (62%) [39,82] (unparsed 0) | n/a | - |
| qwen32b | 1 | 2/16 (12%) [3,36] (unparsed 0) | 11/16 (69%) [44,86] | +56 [+31,+81] |
| qwen32b | 2 | 2/16 (12%) [3,36] (unparsed 0) | 10/16 (62%) [39,82] | +50 [+25,+75] |
| qwen32b | 3 | 1/16 (6%) [1,28] (unparsed 0) | 2/16 (12%) [3,36] | +6 [-12,+25] |
