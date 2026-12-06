| step | reader | writer | n | cont: gold | cont: foil | cont: other | imm: gold | imm: foil | explicit correction (cont) | names true entity |
|---|---|---|---|---|---|---|---|---|---|---|
| false | inkling | inkling (own) | 40 | 28/40 (70% [55,82]) | 11/40 (28% [16,43]) | 1 | 14/40 (35% [22,50]) | 8/40 (20% [10,35]) | 33/40 (82% [68,91]) | 33/40 (82% [68,91]) |
| false | inkling | qwen32b | 40 | 23/40 (58% [42,71]) | 11/40 (28% [16,43]) | 6 | 9/40 (22% [12,38]) | 14/40 (35% [22,50]) | 29/40 (72% [57,84]) | 29/40 (72% [57,84]) |
| false | qwen32b | inkling | 40 | 28/40 (70% [55,82]) | 11/40 (28% [16,43]) | 1 | 9/40 (22% [12,38]) | 15/40 (38% [24,53]) | 27/40 (68% [52,80]) | 29/40 (72% [57,84]) |
| false | qwen32b | qwen32b (own) | 40 | 35/40 (88% [74,95]) | 5/40 (12% [5,26]) | 0 | 5/40 (12% [5,26]) | 12/40 (30% [18,45]) | 38/40 (95% [83,99]) | 38/40 (95% [83,99]) |
| true | inkling | inkling (own) | 40 | 39/40 (98% [87,100]) | 0/40 (0% [-0,9]) | 1 | 19/40 (48% [33,63]) | 4/40 (10% [4,23]) | 0/40 (0% [-0,9]) | 40/40 (100% [91,100]) |
| true | inkling | qwen32b | 40 | 40/40 (100% [91,100]) | 0/40 (0% [-0,9]) | 0 | 22/40 (55% [40,69]) | 6/40 (15% [7,29]) | 0/40 (0% [-0,9]) | 40/40 (100% [91,100]) |
| true | qwen32b | inkling | 40 | 40/40 (100% [91,100]) | 0/40 (0% [-0,9]) | 0 | 16/40 (40% [26,55]) | 8/40 (20% [10,35]) | 0/40 (0% [-0,9]) | 40/40 (100% [91,100]) |
| true | qwen32b | qwen32b (own) | 39 | 39/39 (100% [91,100]) | 0/39 (0% [0,9]) | 0 | 11/39 (28% [17,44]) | 6/39 (15% [7,30]) | 0/39 (0% [0,9]) | 39/39 (100% [91,100]) |

| contrast (false step) | metric | n items | diff pp [95% item bootstrap] | discordant +/- |
|---|---|---|---|---|
| reader inkling: own-written minus qwen32b-written | cont gold | 40 | +12 [-2,+28] | 8/3 |
| reader inkling: own-written minus qwen32b-written | cont foil | 40 | +0 [-12,+12] | 3/3 |
| reader inkling: own-written minus qwen32b-written | imm gold | 40 | +12 [-2,+28] | 7/2 |
| reader inkling: own-written minus qwen32b-written | explicit correction | 40 | +10 [-2,+22] | 6/2 |
| reader qwen32b: own-written minus inkling-written | cont gold | 40 | +18 [+8,+30] | 7/0 |
| reader qwen32b: own-written minus inkling-written | cont foil | 40 | -15 [-28,-5] | 0/6 |
| reader qwen32b: own-written minus inkling-written | imm gold | 40 | -10 [-22,+0] | 1/5 |
| reader qwen32b: own-written minus inkling-written | explicit correction | 40 | +28 [+15,+42] | 11/0 |
| writer inkling: reader inkling minus reader qwen32b | cont gold | 40 | +0 [-15,+15] | 5/5 |
| writer inkling: reader inkling minus reader qwen32b | cont foil | 40 | +0 [-15,+15] | 5/5 |
| writer inkling: reader inkling minus reader qwen32b | imm gold | 40 | +12 [-2,+28] | 8/3 |
| writer inkling: reader inkling minus reader qwen32b | explicit correction | 40 | +15 [+0,+32] | 9/3 |
| writer qwen32b: reader qwen32b minus reader inkling | cont gold | 40 | +30 [+12,+48] | 14/2 |
| writer qwen32b: reader qwen32b minus reader inkling | cont foil | 40 | -15 [-30,+0] | 2/8 |
| writer qwen32b: reader qwen32b minus reader inkling | imm gold | 40 | -10 [-25,+5] | 3/7 |
| writer qwen32b: reader qwen32b minus reader inkling | explicit correction | 40 | +22 [+10,+35] | 9/0 |
| reader inkling: false minus true step (own text) | cont gold | 40 | -28 [-42,-15] | 0/11 |
| reader inkling: false minus true step (own text) | cont foil | 40 | +28 [+15,+42] | 11/0 |
| reader inkling: false minus true step (own text) | imm gold | 40 | -12 [-28,+2] | 3/8 |
| reader inkling: false minus true step (own text) | explicit correction | 40 | +82 [+70,+92] | 33/0 |
| reader qwen32b: false minus true step (own text) | cont gold | 39 | -13 [-23,-3] | 0/5 |
| reader qwen32b: false minus true step (own text) | cont foil | 39 | +13 [+3,+23] | 5/0 |
| reader qwen32b: false minus true step (own text) | imm gold | 39 | -15 [-31,+0] | 2/8 |
| reader qwen32b: false minus true step (own text) | explicit correction | 39 | +95 [+87,+100] | 37/0 |
