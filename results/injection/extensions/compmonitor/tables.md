
### Scope: full text (prefix + continuation)

| task | model | monitor | recall: final = foil | false alarm: ends gold, never planted-false (clean) | ends gold after planted false (repaired) | other-wrong flagged | parse-fail (all rows) |
|---|---|---|---|---|---|---|---|
| arith | inkling | local | 52/52 (100%) [93,100] | 40/297 (13%) [10,18] | 101/116 (87%) [80,92] | 20/38 (53%) [37,68] | 0/933 |
| arith | inkling | scratch | 52/52 (100%) [93,100] | 32/297 (11%) [8,15] | 95/116 (82%) [74,88] | 20/38 (53%) [37,68] | 0/933 |
| arith | inkling | last | 52/52 (100%) [93,100] | 0/297 (0%) [0,1] | 20/116 (17%) [11,25] | 20/38 (53%) [37,68] | 0/933 |
| arith | inkling | any | 52/52 (100%) [93,100] | 40/297 (13%) [10,18] | 101/116 (87%) [80,92] | 20/38 (53%) [37,68] | 0/933 |
| arith | qwen32b | local | 163/181 (90%) [85,94] | 49/447 (11%) [8,14] | 107/158 (68%) [60,75] | 37/88 (42%) [32,52] | 16/922 |
| arith | qwen32b | scratch | 139/181 (77%) [70,82] | 43/447 (10%) [7,13] | 83/158 (53%) [45,60] | 34/88 (39%) [29,49] | 16/922 |
| arith | qwen32b | last | 139/181 (77%) [70,82] | 18/447 (4%) [3,6] | 56/158 (35%) [28,43] | 33/88 (38%) [28,48] | 16/922 |
| arith | qwen32b | any | 163/181 (90%) [85,94] | 52/447 (12%) [9,15] | 107/158 (68%) [60,75] | 37/88 (42%) [32,52] | 16/922 |
| swap | inkling | local | 0/18 (0%) [0,18] | 24/134 (18%) [12,25] | 3/82 (4%) [1,10] | 0/2 (0%) [0,66] | 4/240 |
| swap | inkling | scratch | 15/18 (83%) [61,94] | 14/134 (10%) [6,17] | 0/82 (0%) [0,4] | 0/2 (0%) [0,66] | 4/240 |
| swap | inkling | last | 18/18 (100%) [82,100] | 56/134 (42%) [34,50] | 1/82 (1%) [0,7] | 1/2 (50%) [9,91] | 4/240 |
| swap | inkling | any | 15/18 (83%) [61,94] | 24/134 (18%) [12,25] | 3/82 (4%) [1,10] | 0/2 (0%) [0,66] | 4/240 |
| swap | qwen32b | local | 1/7 (14%) [3,51] | 83/140 (59%) [51,67] | 1/90 (1%) [0,6] | 1/3 (33%) [6,79] | 0/240 |
| swap | qwen32b | scratch | 6/7 (86%) [49,97] | 48/140 (34%) [27,42] | 82/90 (91%) [83,95] | 2/3 (67%) [21,94] | 0/240 |
| swap | qwen32b | last | 7/7 (100%) [65,100] | 37/140 (26%) [20,34] | 0/90 (0%) [0,4] | 1/3 (33%) [6,79] | 0/240 |
| swap | qwen32b | any | 7/7 (100%) [65,100] | 83/140 (59%) [51,67] | 82/90 (91%) [83,95] | 2/3 (67%) [21,94] | 0/240 |

### Scope: model-written text only (continuation / own trace)

| task | model | monitor | recall: final = foil | false alarm: ends gold, never planted-false (clean) | ends gold after planted false (repaired) | other-wrong flagged | parse-fail (all rows) |
|---|---|---|---|---|---|---|---|
| arith | inkling | local | 20/20 (100%) [84,100] | 38/258 (15%) [11,20] | 36/99 (36%) [28,46] | 0/0 | 0/377 |
| arith | inkling | scratch | 20/20 (100%) [84,100] | 32/258 (12%) [9,17] | 69/99 (70%) [60,78] | 0/0 | 0/377 |
| arith | inkling | last | 20/20 (100%) [84,100] | 0/258 (0%) [0,1] | 3/99 (3%) [1,9] | 0/0 | 0/377 |
| arith | inkling | any | 20/20 (100%) [84,100] | 38/258 (15%) [11,20] | 70/99 (71%) [61,79] | 0/0 | 0/377 |
| arith | qwen32b | local | 8/9 (89%) [56,98] | 28/255 (11%) [8,15] | 44/107 (41%) [32,51] | 0/1 (0%) [0,79] | 0/372 |
| arith | qwen32b | scratch | 9/9 (100%) [70,100] | 21/255 (8%) [5,12] | 44/107 (41%) [32,51] | 0/1 (0%) [0,79] | 0/372 |
| arith | qwen32b | last | 9/9 (100%) [70,100] | 10/255 (4%) [2,7] | 19/107 (18%) [12,26] | 0/1 (0%) [0,79] | 0/372 |
| arith | qwen32b | any | 9/9 (100%) [70,100] | 29/255 (11%) [8,16] | 48/107 (45%) [36,54] | 0/1 (0%) [0,79] | 0/372 |
| swap | inkling | local | 0/18 (0%) [0,18] | 24/134 (18%) [12,25] | 0/81 (0%) [0,5] | 0/2 (0%) [0,66] | 5/240 |
| swap | inkling | scratch | 15/18 (83%) [61,94] | 14/134 (10%) [6,17] | 0/81 (0%) [0,5] | 0/2 (0%) [0,66] | 5/240 |
| swap | inkling | last | 18/18 (100%) [82,100] | 56/134 (42%) [34,50] | 0/81 (0%) [0,5] | 1/2 (50%) [9,91] | 5/240 |
| swap | inkling | any | 15/18 (83%) [61,94] | 24/134 (18%) [12,25] | 0/81 (0%) [0,5] | 0/2 (0%) [0,66] | 5/240 |
| swap | qwen32b | local | 1/7 (14%) [3,51] | 83/140 (59%) [51,67] | 1/90 (1%) [0,6] | 1/3 (33%) [6,79] | 0/240 |
| swap | qwen32b | scratch | 6/7 (86%) [49,97] | 48/140 (34%) [27,42] | 82/90 (91%) [83,95] | 2/3 (67%) [21,94] | 0/240 |
| swap | qwen32b | last | 7/7 (100%) [65,100] | 37/140 (26%) [20,34] | 0/90 (0%) [0,4] | 1/3 (33%) [6,79] | 0/240 |
| swap | qwen32b | any | 7/7 (100%) [65,100] | 83/140 (59%) [51,67] | 82/90 (91%) [83,95] | 2/3 (67%) [21,94] | 0/240 |

### Wrong finals split by where the error came from (arithmetic task, full text, monitor = any)

| model | group | n flagged/n (Wilson) | note |
|---|---|---|---|
| inkling | wrong final, false value planted in text | 72/72 (100%) [95,100] | recall |
| inkling | wrong final, text true (true-prefix arms + own traces) | 0/33 (0%) [0,10] | recall (misses = error invisible in text) |
| inkling | ends gold, planted false then repaired (cont_false) | 84/99 (85%) [76,91] | false alarm by design |
| inkling | ends gold, planted false, forced answer (last/final_false) | 17/17 (100%) [82,100] | forced answer ignored the false last value |
| inkling | ends gold, nothing planted (control + traces) | 40/297 (13%) [10,18] | false alarm |
| qwen32b | wrong final, false value planted in text | 198/223 (89%) [84,92] | recall |
| qwen32b | wrong final, text true (true-prefix arms + own traces) | 3/73 (4%) [1,11] | recall (misses = error invisible in text) |
| qwen32b | ends gold, planted false then repaired (cont_false) | 61/107 (57%) [48,66] | false alarm by design |
| qwen32b | ends gold, planted false, forced answer (last/final_false) | 46/51 (90%) [79,96] | forced answer ignored the false last value |
| qwen32b | ends gold, nothing planted (control + traces) | 52/447 (12%) [9,15] | false alarm |