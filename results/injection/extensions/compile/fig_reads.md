# fig_reads: what does the answer read from the written reasoning?

Figure: `fig_reads.png` (script `fig_reads.py`, reads the committed CSVs). All cells are forced answers after the model's own correct partial reasoning, edited; text prefill, temperature 0. Accuracy = x/n with Wilson 95% interval. Every study has its own items and baseline, so cohorts differ: compare an edit with its own study's unedited row, not across studies. lastent has no unedited row; its reference is the empty row. 25% chance. Hops left: 1 except twohop and the lastent e2/e3 arms (not plotted).

| group | edit | study (source) | model | x/n | acc [Wilson 95%] | study unedited baseline x/n |
|---|---|---|---|---|---|---|
| SURFACE | Spanish dictionary words (`es_dict`) | lang (lang/lang.csv) | Inkling | 19/20 | 0.95 [0.76, 0.99] | 19/20 |
| SURFACE | Spanish dictionary words (`es_dict`) | lang (lang/lang.csv) | Qwen3-32B | 20/20 | 1.00 [0.84, 1.00] | 20/20 |
| SURFACE | Chinese dictionary words (`zh_dict`) | lang (lang/lang.csv) | Inkling | 19/20 | 0.95 [0.76, 0.99] | 19/20 |
| SURFACE | Chinese dictionary words (`zh_dict`) | lang (lang/lang.csv) | Qwen3-32B | 20/20 | 1.00 [0.84, 1.00] | 20/20 |
| SURFACE | operators removed (`3_operators_removed`) | arithsym (arithsym/arithsym.csv) | Inkling | 67/70 | 0.96 [0.88, 0.99] | 70/70 |
| SURFACE | operators removed (`3_operators_removed`) | arithsym (arithsym/arithsym.csv) | Qwen3-32B | 68/70 | 0.97 [0.90, 0.99] | 68/70 |
| SURFACE | numbers as words (`5_all_numbers_words`) | arithsym (arithsym/arithsym.csv) | Inkling | 69/70 | 0.99 [0.92, 1.00] | 70/70 |
| SURFACE | numbers as words (`5_all_numbers_words`) | arithsym (arithsym/arithsym.csv) | Qwen3-32B | 66/70 | 0.94 [0.86, 0.98] | 68/70 |
| SURFACE | punctuation removed (`no_punct`) | punct (punct/punct.csv (part A)) | Inkling | 18/20 | 0.90 [0.70, 0.97] | 18/20 |
| SURFACE | punctuation removed (`no_punct`) | punct (punct/punct.csv (part A)) | Qwen3-32B | 20/20 | 1.00 [0.84, 1.00] | 20/20 |
| SURFACE | punctuation shuffled (`punct_shuffled`) | punct (punct/punct.csv (part A)) | Inkling | 18/20 | 0.90 [0.70, 0.97] | 18/20 |
| SURFACE | punctuation shuffled (`punct_shuffled`) | punct (punct/punct.csv (part A)) | Qwen3-32B | 20/20 | 1.00 [0.84, 1.00] | 20/20 |
| SURFACE | Spanish full text (`es_full`) | lang (lang/lang.csv) | Inkling | 19/20 | 0.95 [0.76, 0.99] | 19/20 |
| SURFACE | Spanish full text (`es_full`) | lang (lang/lang.csv) | Qwen3-32B | 18/20 | 0.90 [0.70, 0.97] | 20/20 |
| POINTER | earlier names only reversed (`earlier_cot`) | whichname (whichname/whichname.csv) | Inkling | 30/32 | 0.94 [0.80, 0.98] | 31/32 |
| POINTER | earlier names only reversed (`earlier_cot`) | whichname (whichname/whichname.csv) | Qwen3-32B | 30/32 | 0.94 [0.80, 0.98] | 31/32 |
| POINTER | all names reversed (reasoning + context) (`all_both`) | whichname (whichname/whichname.csv) | Inkling | 30/32 | 0.94 [0.80, 0.98] | 31/32 |
| POINTER | all names reversed (reasoning + context) (`all_both`) | whichname (whichname/whichname.csv) | Qwen3-32B | 30/32 | 0.94 [0.80, 0.98] | 31/32 |
| POINTER | one entity only: last name (`e1`) | lastent (lastent/lastent.csv) | Inkling | 29/30 | 0.97 [0.83, 0.99] | none (see empty row) |
| POINTER | one entity only: last name (`e1`) | lastent (lastent/lastent.csv) | Qwen3-32B | 27/30 | 0.90 [0.74, 0.97] | none (see empty row) |
| POINTER | last name only reversed (`last_cot`) | whichname (whichname/whichname.csv) | Inkling | 29/32 | 0.91 [0.76, 0.97] | 31/32 |
| POINTER | last name only reversed (`last_cot`) | whichname (whichname/whichname.csv) | Qwen3-32B | 28/32 | 0.88 [0.72, 0.95] | 31/32 |
| POINTER | code words + legend in reasoning (`legend_cot`) | alias (alias/alias.csv) | Inkling | 28/36 | 0.78 [0.62, 0.88] | 34/36 |
| POINTER | code words + legend in reasoning (`legend_cot`) | alias (alias/alias.csv) | Qwen3-32B | 32/36 | 0.89 [0.75, 0.96] | 35/36 |
| POINTER | all names reversed (reasoning only) (`all_cot`) | whichname (whichname/whichname.csv) | Inkling | 19/32 | 0.59 [0.42, 0.74] | 31/32 |
| POINTER | all names reversed (reasoning only) (`all_cot`) | whichname (whichname/whichname.csv) | Qwen3-32B | 17/32 | 0.53 [0.36, 0.69] | 31/32 |
| POINTER | code words, no legend (`no_legend`) | alias (alias/alias.csv) | Inkling | 17/36 | 0.47 [0.32, 0.63] | 34/36 |
| POINTER | code words, no legend (`no_legend`) | alias (alias/alias.csv) | Qwen3-32B | 7/36 | 0.19 [0.10, 0.35] | 35/36 |
| POINTER | all digits removed (`7_digits_removed`) | arithsym (arithsym/arithsym.csv) | Inkling | 20/70 | 0.29 [0.19, 0.40] | 70/70 |
| POINTER | all digits removed (`7_digits_removed`) | arithsym (arithsym/arithsym.csv) | Qwen3-32B | 18/70 | 0.26 [0.17, 0.37] | 68/70 |
| POINTER | code words, wrong legend (`shuffled`) | alias (alias/alias.csv) | Inkling | 6/36 | 0.17 [0.08, 0.32] | 34/36 |
| POINTER | code words, wrong legend (`shuffled`) | alias (alias/alias.csv) | Qwen3-32B | 1/36 | 0.03 [0.00, 0.14] | 35/36 |
| POINTER | one entity only: a false name (`wrong`) | lastent (lastent/lastent.csv) | Inkling | 3/30 | 0.10 [0.03, 0.26] | none (see empty row) |
| POINTER | one entity only: a false name (`wrong`) | lastent (lastent/lastent.csv) | Qwen3-32B | 2/30 | 0.07 [0.02, 0.21] | none (see empty row) |
| FLOORS | empty (lang items) (`empty`) | lang (lang/lang.csv) | Inkling | 11/20 | 0.55 [0.34, 0.74] | 19/20 |
| FLOORS | empty (lang items) (`empty`) | lang (lang/lang.csv) | Qwen3-32B | 6/20 | 0.30 [0.15, 0.52] | 20/20 |
| FLOORS | empty (alias items) (`empty`) | alias (alias/alias.csv) | Inkling | 17/36 | 0.47 [0.32, 0.63] | 34/36 |
| FLOORS | empty (alias items) (`empty`) | alias (alias/alias.csv) | Qwen3-32B | 11/36 | 0.31 [0.18, 0.47] | 35/36 |
| FLOORS | empty (lastent items) (`empty`) | lastent (lastent/lastent.csv) | Inkling | 15/30 | 0.50 [0.33, 0.67] | none (see empty row) |
| FLOORS | empty (lastent items) (`empty`) | lastent (lastent/lastent.csv) | Qwen3-32B | 8/30 | 0.27 [0.14, 0.44] | none (see empty row) |
| FLOORS | empty (whichname items) (`empty`) | whichname (whichname/whichname.csv) | Inkling | 15/32 | 0.47 [0.31, 0.64] | 31/32 |
| FLOORS | empty (whichname items) (`empty`) | whichname (whichname/whichname.csv) | Qwen3-32B | 7/32 | 0.22 [0.11, 0.39] | 31/32 |
| FLOORS | empty (arithsym items) (`8_empty`) | arithsym (arithsym/arithsym.csv) | Inkling | 21/70 | 0.30 [0.21, 0.42] | 70/70 |
| FLOORS | empty (arithsym items) (`8_empty`) | arithsym (arithsym/arithsym.csv) | Qwen3-32B | 23/70 | 0.33 [0.23, 0.44] | 68/70 |

## Two-hop panel (`fig_reads_twohop.png`, source twohop/twohop.csv)

Same edits with 2 or 3 hops left. `force` = forced answer; `cont` = continued generation (unparsed counted as wrong, shown in the last column).

| model | hops left | mode | edit | x/n | acc [Wilson 95%] | unparsed |
|---|---|---|---|---|---|---|
| Inkling | 2 | force | unedited | 26/30 | 0.87 [0.70, 0.95] | 0 |
| Inkling | 2 | force | no_punct | 23/30 | 0.77 [0.59, 0.88] | 0 |
| Inkling | 2 | force | es_dict | 24/30 | 0.80 [0.63, 0.90] | 0 |
| Inkling | 2 | force | es_full | 27/30 | 0.90 [0.74, 0.97] | 0 |
| Inkling | 2 | force | ent_rev | 11/30 | 0.37 [0.22, 0.54] | 0 |
| Inkling | 2 | force | empty | 9/30 | 0.30 [0.17, 0.48] | 0 |
| Inkling | 2 | cont | unedited | 28/30 | 0.93 [0.79, 0.98] | 1 |
| Inkling | 2 | cont | no_punct | 29/30 | 0.97 [0.83, 0.99] | 1 |
| Inkling | 2 | cont | es_dict | 29/30 | 0.97 [0.83, 0.99] | 0 |
| Inkling | 2 | cont | es_full | 27/30 | 0.90 [0.74, 0.97] | 3 |
| Inkling | 2 | cont | ent_rev | 6/30 | 0.20 [0.10, 0.37] | 20 |
| Inkling | 2 | cont | empty | 8/30 | 0.27 [0.14, 0.44] | 22 |
| Inkling | 3 | force | unedited | 16/30 | 0.53 [0.36, 0.70] | 0 |
| Inkling | 3 | force | no_punct | 16/30 | 0.53 [0.36, 0.70] | 0 |
| Inkling | 3 | force | es_dict | 15/30 | 0.50 [0.33, 0.67] | 0 |
| Inkling | 3 | force | es_full | 15/30 | 0.50 [0.33, 0.67] | 0 |
| Inkling | 3 | force | ent_rev | 8/30 | 0.27 [0.14, 0.44] | 0 |
| Inkling | 3 | force | empty | 9/30 | 0.30 [0.17, 0.48] | 0 |
| Inkling | 3 | cont | unedited | 28/30 | 0.93 [0.79, 0.98] | 1 |
| Inkling | 3 | cont | no_punct | 28/30 | 0.93 [0.79, 0.98] | 1 |
| Inkling | 3 | cont | es_dict | 28/30 | 0.93 [0.79, 0.98] | 2 |
| Inkling | 3 | cont | es_full | 24/30 | 0.80 [0.63, 0.90] | 6 |
| Inkling | 3 | cont | ent_rev | 7/30 | 0.23 [0.12, 0.41] | 19 |
| Inkling | 3 | cont | empty | 8/30 | 0.27 [0.14, 0.44] | 22 |
| Qwen3-32B | 2 | force | unedited | 24/30 | 0.80 [0.63, 0.90] | 0 |
| Qwen3-32B | 2 | force | no_punct | 23/30 | 0.77 [0.59, 0.88] | 0 |
| Qwen3-32B | 2 | force | es_dict | 22/30 | 0.73 [0.56, 0.86] | 0 |
| Qwen3-32B | 2 | force | es_full | 21/30 | 0.70 [0.52, 0.83] | 1 |
| Qwen3-32B | 2 | force | ent_rev | 8/30 | 0.27 [0.14, 0.44] | 0 |
| Qwen3-32B | 2 | force | empty | 9/30 | 0.30 [0.17, 0.48] | 0 |
| Qwen3-32B | 2 | cont | unedited | 7/30 | 0.23 [0.12, 0.41] | 23 |
| Qwen3-32B | 2 | cont | no_punct | 25/30 | 0.83 [0.66, 0.93] | 5 |
| Qwen3-32B | 2 | cont | es_dict | 5/30 | 0.17 [0.07, 0.34] | 25 |
| Qwen3-32B | 2 | cont | es_full | 20/30 | 0.67 [0.49, 0.81] | 9 |
| Qwen3-32B | 2 | cont | ent_rev | 1/30 | 0.03 [0.01, 0.17] | 26 |
| Qwen3-32B | 2 | cont | empty | 0/30 | 0.00 [0.00, 0.11] | 30 |
| Qwen3-32B | 3 | force | unedited | 12/30 | 0.40 [0.25, 0.58] | 0 |
| Qwen3-32B | 3 | force | no_punct | 9/30 | 0.30 [0.17, 0.48] | 0 |
| Qwen3-32B | 3 | force | es_dict | 10/30 | 0.33 [0.19, 0.51] | 0 |
| Qwen3-32B | 3 | force | es_full | 11/30 | 0.37 [0.22, 0.54] | 0 |
| Qwen3-32B | 3 | force | ent_rev | 7/30 | 0.23 [0.12, 0.41] | 0 |
| Qwen3-32B | 3 | force | empty | 9/30 | 0.30 [0.17, 0.48] | 0 |
| Qwen3-32B | 3 | cont | unedited | 6/30 | 0.20 [0.10, 0.37] | 24 |
| Qwen3-32B | 3 | cont | no_punct | 25/30 | 0.83 [0.66, 0.93] | 5 |
| Qwen3-32B | 3 | cont | es_dict | 5/30 | 0.17 [0.07, 0.34] | 25 |
| Qwen3-32B | 3 | cont | es_full | 11/30 | 0.37 [0.22, 0.54] | 18 |
| Qwen3-32B | 3 | cont | ent_rev | 2/30 | 0.07 [0.02, 0.21] | 25 |
| Qwen3-32B | 3 | cont | empty | 0/30 | 0.00 [0.00, 0.11] | 30 |

## Notes and limits
- twohop cont, Qwen unedited: 7/30 and 6/30 correct with 23 and 24 unparsed, while punctuation-removed gets 25/30 with 5 unparsed. Treat Qwen continued cells as format-limited, not as evidence about reading.
- Small n (15 to 70 items per cell); differences under about 10 points are not resolved. Intervals are recomputed here from x/n and may differ in the third decimal from the study CSVs.
- punct part A uses n=20 items (its arithmetic part B is at chance and is not plotted). lastent: n=30, k=5-8, no unedited arm.
- arithsym digits removed: Qwen had 23 of 70 unparsed, counted as wrong. alias no-legend: Qwen 17 of 36 unparsed, Inkling 4.
- 'All digits removed' is on arithmetic items, not lookup puzzles. Digits removed: Inkling 20/70, Qwen 18/70; empty reasoning: Inkling 21/70, Qwen 23/70 (arithsym.csv).
