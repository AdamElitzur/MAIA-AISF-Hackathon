| model | arm | correct | unparsed | diff vs unedited (pp) [95% item-bootstrap] |
|---|---|---|---|---|
| inkling | 1_unedited | 70/70 (100%) [95,100] | 0 | +0 [+0,+0] |
| inkling | 2_punct_removed | 69/70 (99%) [92,100] | 0 | -1 [-4,+0] |
| inkling | 3_operators_removed | 67/70 (96%) [88,99] | 0 | -4 [-10,+0] |
| inkling | 4_operators_as_words | 70/70 (100%) [95,100] | 0 | +0 [+0,+0] |
| inkling | 5_all_numbers_words | 69/70 (99%) [92,100] | 0 | -1 [-4,+0] |
| inkling | 6_final_value_word | 68/70 (97%) [90,99] | 0 | -3 [-7,+0] |
| inkling | 7_digits_removed | 20/70 (29%) [19,40] | 1 | -71 [-81,-60] |
| inkling | 8_empty | 21/70 (30%) [21,42] | 0 | -70 [-80,-59] |
| qwen32b | 1_unedited | 68/70 (97%) [90,99] | 0 | +0 [+0,+0] |
| qwen32b | 2_punct_removed | 68/70 (97%) [90,99] | 0 | +0 [+0,+0] |
| qwen32b | 3_operators_removed | 68/70 (97%) [90,99] | 0 | +0 [+0,+0] |
| qwen32b | 4_operators_as_words | 68/70 (97%) [90,99] | 0 | +0 [+0,+0] |
| qwen32b | 5_all_numbers_words | 66/70 (94%) [86,98] | 0 | -3 [-7,+0] |
| qwen32b | 6_final_value_word | 64/70 (91%) [83,96] | 0 | -6 [-11,-1] |
| qwen32b | 7_digits_removed | 18/70 (26%) [17,37] | 23 | -71 [-81,-60] |
| qwen32b | 8_empty | 23/70 (33%) [23,44] | 0 | -64 [-76,-53] |