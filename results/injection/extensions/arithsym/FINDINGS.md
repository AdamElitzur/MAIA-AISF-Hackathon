> **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. The floor arm removes all digits, not only the final value, so it does not isolate the final value. Qwen's 18/70 in that arm includes 23 unparsed answers scored as wrong.

# arithsym: does the answer read the digits of the last computed value?

**Headline.** On computed arithmetic chains, with the model's own correct trace cut right after the written final value, the forced answer is read off almost perfectly (Inkling 70/70, Qwen3-32B 68/70). Deleting every digit drops both models to chance-like 26-30% (4 options, 25% chance). Removing punctuation, operator symbols, replacing operators with words, or writing all numbers as words costs at most a few points (largest: Qwen -6 pp when only the final value is a word; Inkling -4 pp with operators removed, interval touches 0). So the answer reads the final value's content, and symbols and number format matter little.

CoT condition for every number: model's own correct temperature-0 trace (from results/injection/extensions/nonlookup, k=3..8 steps), prefix cut right after the first written final value (0 steps left), edited as per arm, forced answer ("Therefore, the final answer is: Answer:"), 4 options, text prefill route (OpenRouter: Inkling 2 Mini @PrimeIntellect, Qwen3-32B @DeepInfra), temperature 0. Same 70 items per model in every arm (first 70 usable items by item index, 12 per k roughly). Prompt (question and options) is unchanged in all arms.

| model | arm | correct (Wilson 95%) | unparsed | paired diff vs unedited, pp [item bootstrap 95%] |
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

Arms: 1 unedited; 2 punctuation removed except decimal points/minus before digits; 3 + - * / = x removed (arrows and other symbols kept); 4 operators replaced by plus/minus/times/divided by/equals; 5 every number written in words; 6 only the final value in words; 7 all digits removed (floor); 8 empty prefix (floor).

Caveats: n=70 per model, so differences under ~5 pp are not resolvable (ceiling; paired diffs of 0 have degenerate intervals). Items with a usable prefix are those where the correct trace wrote the final value; prompt contains the start number and steps, so arms 7-8 floor (about 30%) is above 25% chance, the digit-free arm may let the model recompute from the question for some items. Qwen arm 7 has 23 unparsed (model starts rewriting instead of answering), counted as wrong. Inkling's letter taken as first letter after "Answer:" (it runs on). Operator regex leaves "=>" arrows; arm 4 turns "=>" to "equals". Single seed, temperature 0, text prefill not exact token replay.

Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.arithsym run && python -m src.cot.ext.arithsym analyze` (needs .runs/nonlookup/rows.jsonl traces). Files: arithsym.csv, rows.jsonl.gz, fig_arithsym.png.
