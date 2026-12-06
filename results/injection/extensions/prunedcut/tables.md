rows 450; complete items (all 6 arms) 75; unparsed (counted wrong): {('inkling', 'cut_G'): 1}

inkling (text route, T=0; 42-item cohort k=6-8 synthetic+frozen; n=40 items with derived 3-left cut)
| arm | correct/n | acc [Wilson 95%] | mean facts |
|---|---|---|---|
| cut_F | 25/40 | 62% [47,76] | 28.0 |
| cut_G | 32/40 | 80% [65,90] | 16.0 |
| cut_R | 24/40 | 60% [45,74] | 12.0 |
| fresh_F | 40/40 | 100% [91,100] | 28.0 |
| fresh_G | 40/40 | 100% [91,100] | 16.0 |
| fresh_R | 40/40 | 100% [91,100] | 12.0 |
| paired contrast | est [item bootstrap 95%] |
|---|---|
| gap_F = cut_F - fresh_F | -38pp [-52,-22] |
| gap_G = cut_G - fresh_G (equal fact list) | -20pp [-32,-8] |
| gap_R = cut_R - fresh_R (equal 12-fact list) | -40pp [-55,-25] |
| interaction gap_G - gap_F | +18pp [+0,+35] |
| interaction gap_R - gap_F | -2pp [-20,+15] |
| pruning effect on cut: cut_G - cut_F | +18pp [+0,+35] |
| pruning effect on cut: cut_R - cut_F | -2pp [-20,+15] |
| pruning effect on fresh: fresh_G - fresh_F | +0pp [+0,+0] |
| pruning effect on fresh: fresh_R - fresh_F | +0pp [+0,+0] |

qwen32b (text route, T=0; 42-item cohort k=6-8 synthetic+frozen; n=35 items with derived 3-left cut)
| arm | correct/n | acc [Wilson 95%] | mean facts |
|---|---|---|---|
| cut_F | 16/35 | 46% [30,62] | 28.5 |
| cut_G | 20/35 | 57% [41,72] | 16.1 |
| cut_R | 21/35 | 60% [44,74] | 12.0 |
| fresh_F | 24/35 | 69% [52,81] | 28.5 |
| fresh_G | 29/35 | 83% [67,92] | 16.1 |
| fresh_R | 34/35 | 97% [85,99] | 12.0 |
| paired contrast | est [item bootstrap 95%] |
|---|---|
| gap_F = cut_F - fresh_F | -23pp [-43,-3] |
| gap_G = cut_G - fresh_G (equal fact list) | -26pp [-43,-9] |
| gap_R = cut_R - fresh_R (equal 12-fact list) | -37pp [-54,-23] |
| interaction gap_G - gap_F | -3pp [-23,+20] |
| interaction gap_R - gap_F | -14pp [-37,+9] |
| pruning effect on cut: cut_G - cut_F | +11pp [-9,+31] |
| pruning effect on cut: cut_R - cut_F | +14pp [-6,+34] |
| pruning effect on fresh: fresh_G - fresh_F | +14pp [-3,+31] |
| pruning effect on fresh: fresh_R - fresh_F | +29pp [+11,+46] |
