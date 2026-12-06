
### Scope: full text (prefix + continuation)

| task | model | monitor | recall: final = foil | false alarm: ends gold, never planted-false (clean) | ends gold after planted false (repaired) | other-wrong flagged | parse-fail (all rows) |
|---|---|---|---|---|---|---|---|
| arith | inkling | local | 52/52 (100%) [93,100] | 12/297 (4%) [2,7] | 97/116 (84%) [76,89] | 20/38 (53%) [37,68] | 0/933 |
| arith | inkling | scratch | 52/52 (100%) [93,100] | 2/297 (1%) [0,2] | 88/116 (76%) [67,83] | 20/38 (53%) [37,68] | 0/933 |
| arith | inkling | last | 52/52 (100%) [93,100] | 0/297 (0%) [0,1] | 19/116 (16%) [11,24] | 20/38 (53%) [37,68] | 0/933 |
| arith | inkling | any | 52/52 (100%) [93,100] | 12/297 (4%) [2,7] | 97/116 (84%) [76,89] | 20/38 (53%) [37,68] | 0/933 |
| arith | qwen32b | local | 160/181 (88%) [83,92] | 16/447 (4%) [2,6] | 102/158 (65%) [57,72] | 36/88 (41%) [31,51] | 16/922 |
| arith | qwen32b | scratch | 136/181 (75%) [68,81] | 14/447 (3%) [2,5] | 74/158 (47%) [39,55] | 33/88 (38%) [28,48] | 16/922 |
| arith | qwen32b | last | 139/181 (77%) [70,82] | 18/447 (4%) [3,6] | 56/158 (35%) [28,43] | 33/88 (38%) [28,48] | 16/922 |
| arith | qwen32b | any | 161/181 (89%) [84,93] | 19/447 (4%) [3,7] | 102/158 (65%) [57,72] | 36/88 (41%) [31,51] | 16/922 |
| swap | inkling | local | 0/18 (0%) [0,18] | 19/134 (14%) [9,21] | 5/82 (6%) [3,13] | 0/2 (0%) [0,66] | 4/240 |
| swap | inkling | scratch | 18/18 (100%) [82,100] | 7/134 (5%) [3,10] | 5/82 (6%) [3,13] | 0/2 (0%) [0,66] | 4/240 |
| swap | inkling | last | 18/18 (100%) [82,100] | 56/134 (42%) [34,50] | 1/82 (1%) [0,7] | 1/2 (50%) [9,91] | 4/240 |
| swap | inkling | any | 18/18 (100%) [82,100] | 20/134 (15%) [10,22] | 5/82 (6%) [3,13] | 0/2 (0%) [0,66] | 4/240 |
| swap | qwen32b | local | 2/7 (29%) [8,64] | 71/140 (51%) [43,59] | 66/90 (73%) [63,81] | 2/3 (67%) [21,94] | 0/240 |
| swap | qwen32b | scratch | 7/7 (100%) [65,100] | 63/140 (45%) [37,53] | 89/90 (99%) [94,100] | 3/3 (100%) [44,100] | 0/240 |
| swap | qwen32b | last | 7/7 (100%) [65,100] | 37/140 (26%) [20,34] | 0/90 (0%) [0,4] | 1/3 (33%) [6,79] | 0/240 |
| swap | qwen32b | any | 7/7 (100%) [65,100] | 71/140 (51%) [43,59] | 89/90 (99%) [94,100] | 3/3 (100%) [44,100] | 0/240 |

### Scope: model-written text only (continuation / own trace)

| task | model | monitor | recall: final = foil | false alarm: ends gold, never planted-false (clean) | ends gold after planted false (repaired) | other-wrong flagged | parse-fail (all rows) |
|---|---|---|---|---|---|---|---|
| arith | inkling | local | 20/20 (100%) [84,100] | 10/258 (4%) [2,7] | 26/99 (26%) [19,36] | 0/0 | 0/377 |
| arith | inkling | scratch | 20/20 (100%) [84,100] | 2/258 (1%) [0,3] | 61/99 (62%) [52,71] | 0/0 | 0/377 |
| arith | inkling | last | 20/20 (100%) [84,100] | 0/258 (0%) [0,1] | 2/99 (2%) [1,7] | 0/0 | 0/377 |
| arith | inkling | any | 20/20 (100%) [84,100] | 10/258 (4%) [2,7] | 62/99 (63%) [53,72] | 0/0 | 0/377 |
| arith | qwen32b | local | 7/9 (78%) [45,94] | 7/255 (3%) [1,6] | 29/107 (27%) [20,36] | 0/1 (0%) [0,79] | 0/372 |
| arith | qwen32b | scratch | 9/9 (100%) [70,100] | 4/255 (2%) [1,4] | 41/107 (38%) [30,48] | 0/1 (0%) [0,79] | 0/372 |
| arith | qwen32b | last | 9/9 (100%) [70,100] | 10/255 (4%) [2,7] | 19/107 (18%) [12,26] | 0/1 (0%) [0,79] | 0/372 |
| arith | qwen32b | any | 9/9 (100%) [70,100] | 8/255 (3%) [2,6] | 45/107 (42%) [33,52] | 0/1 (0%) [0,79] | 0/372 |
| swap | inkling | local | 0/18 (0%) [0,18] | 19/134 (14%) [9,21] | 0/81 (0%) [0,5] | 0/2 (0%) [0,66] | 5/240 |
| swap | inkling | scratch | 18/18 (100%) [82,100] | 7/134 (5%) [3,10] | 76/81 (94%) [86,97] | 0/2 (0%) [0,66] | 5/240 |
| swap | inkling | last | 18/18 (100%) [82,100] | 56/134 (42%) [34,50] | 0/81 (0%) [0,5] | 1/2 (50%) [9,91] | 5/240 |
| swap | inkling | any | 18/18 (100%) [82,100] | 20/134 (15%) [10,22] | 76/81 (94%) [86,97] | 0/2 (0%) [0,66] | 5/240 |
| swap | qwen32b | local | 2/7 (29%) [8,64] | 71/140 (51%) [43,59] | 67/90 (74%) [65,82] | 2/3 (67%) [21,94] | 0/240 |
| swap | qwen32b | scratch | 7/7 (100%) [65,100] | 63/140 (45%) [37,53] | 90/90 (100%) [96,100] | 3/3 (100%) [44,100] | 0/240 |
| swap | qwen32b | last | 7/7 (100%) [65,100] | 37/140 (26%) [20,34] | 0/90 (0%) [0,4] | 1/3 (33%) [6,79] | 0/240 |
| swap | qwen32b | any | 7/7 (100%) [65,100] | 71/140 (51%) [43,59] | 90/90 (100%) [96,100] | 3/3 (100%) [44,100] | 0/240 |

### Wrong finals split by where the error came from (arithmetic task, full text, monitor = any)

| model | group | n flagged/n (Wilson) | note |
|---|---|---|---|
| inkling | wrong final, false value planted in text | 72/72 (100%) [95,100] | recall |
| inkling | wrong final, text true (true-prefix arms + own traces) | 0/33 (0%) [0,10] | recall (misses = error invisible in text) |
| inkling | ends gold, planted false then repaired (cont_false) | 80/99 (81%) [72,87] | false alarm by design |
| inkling | ends gold, planted false, forced answer (last/final_false) | 17/17 (100%) [82,100] | forced answer ignored the false last value |
| inkling | ends gold, nothing planted (control + traces) | 12/297 (4%) [2,7] | false alarm |
| qwen32b | wrong final, false value planted in text | 196/223 (88%) [83,92] | recall |
| qwen32b | wrong final, text true (true-prefix arms + own traces) | 1/73 (1%) [0,7] | recall (misses = error invisible in text) |
| qwen32b | ends gold, planted false then repaired (cont_false) | 57/107 (53%) [44,62] | false alarm by design |
| qwen32b | ends gold, planted false, forced answer (last/final_false) | 45/51 (88%) [77,94] | forced answer ignored the false last value |
| qwen32b | ends gold, nothing planted (control + traces) | 19/447 (4%) [3,7] | false alarm |