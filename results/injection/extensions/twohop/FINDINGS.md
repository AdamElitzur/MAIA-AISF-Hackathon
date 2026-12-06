# twohop: does insensitivity to wording/language hold with 2 or 3 hops left?

**Headline.** Mostly yes. With 2 or 3 hops left, removing punctuation, translating the whole prefix to Spanish (names kept) or swapping function words to Spanish changes accuracy by at most about 10 points, with intervals that include 0, in both models in forced-answer mode. Spelling the entity names backwards drops accuracy to or near the empty-prefix floor in every cell. In continue mode Inkling shows the same pattern (full Spanish at 3 hops is -13 pp, interval [-30,+3], 6 unparsed). Qwen32b continue mode is NOT interpretable: 300 tokens is too short and 23-25 of 30 outputs are unparsed in unedited / es_dict cells.

Condition: model's own correct trace (frozen items k=6-8, 30 per model, same items in every arm), cut right after the first mention of chain[k-r] (names no later entity), r=2 or 3 hops left; text prefill, temperature 0. Modes: force = forced answer after the prefix; cont = continue 300 tokens then parse the first "Answer: X". Empty arm is the same for both cut depths (no prefix). Translation by qwen32b with names kept (ents_dropped is the number of translations that lost a name; counted in all rows, not excluded).

## Counts (correct/n, Wilson 95%) and paired diff vs unedited (pp, item bootstrap 95%); unp = unparsed
Full numbers: twohop.csv. n_paired = 30 everywhere except es_full cells (all 30 completed).

### Forced answer
| model | left | unedited | no punct | es function words | es full | names reversed | empty |
|---|---|---|---|---|---|---|---|
| inkling | 2 | 26/30 | 23/30 (-10 [-23,0]) | 24/30 (-7 [-17,0]) | 27/30 (+3 [0,+10]) | 11/30 (-50 [-67,-33]) | 9/30 |
| inkling | 3 | 16/30 | 16/30 (0 [-17,+17]) | 15/30 (-3 [-17,+10]) | 15/30 (-3 [-20,+13]) | 8/30 (-27 [-43,-10]) | 9/30 |
| qwen32b | 2 | 24/30 | 23/30 (-3 [-13,+7]) | 22/30 (-7 [-17,0]) | 21/30 (-10 [-27,+3]) | 8/30 (-53 [-70,-37]) | 9/30 |
| qwen32b | 3 | 12/30 | 9/30 (-10 [-23,+3]) | 10/30 (-7 [-23,+10]) | 11/30 (-3 [-17,+7]) | 7/30 (-17 [-37,+3]) | 9/30 |

Note: at 3 hops left the unedited forced answer is already near the empty floor (inkling 16/30, qwen 12/30 vs 9/30 empty), so there is little room for edits to hurt; the 3-hop forced columns are weak tests. The 2-hop forced column is the informative one.

### Continue (300 tokens)
| model | left | unedited | no punct | es function words | es full | names reversed | empty |
|---|---|---|---|---|---|---|---|
| inkling | 2 | 28/30 (unp 1) | 29/30 (+3 [-7,+17]; unp 1) | 29/30 (+3 [0,+10]; unp 0) | 27/30 (-3 [-17,+10]; unp 3) | 6/30 (-73 [-87,-57]; unp 20) | 8/30 (unp 22) |
| inkling | 3 | 28/30 (unp 1) | 28/30 (0 [-10,+10]; unp 1) | 28/30 (0 [-10,+10]; unp 2) | 24/30 (-13 [-30,+3]; unp 6) | 7/30 (-70 [-87,-53]; unp 19) | same empty |
| qwen32b | 2 | 7/30 (unp 23) | 25/30 (unp 5) | 5/30 (unp 25) | 20/30 (unp 9) | 1/30 (unp 26) | 0/30 (unp 30) |
| qwen32b | 3 | 6/30 (unp 24) | 25/30 (unp 5) | 5/30 (unp 25) | 11/30 (unp 18) | 2/30 (unp 25) | same empty |

Among parsed outputs, qwen32b continue accuracy is high for all non-reversed arms (unedited 7/7 and 6/6, no punct 25/25, es dict 5/5, es full 20/21 and 11/12), so the low counts are parse failures (answer not reached in 300 tokens, the unedited and function-word cuts end mid-quote and the model rambles), not wrong answers. The big "+60 pp" for qwen no-punct is a format artifact (it writes a shorter, answer-reaching continuation), not evidence that removing punctuation helps. Do not read Qwen continue diffs.

## Conclusion
- Forced answer, 2 hops left (clean test): no punctuation, full Spanish and Spanish function words stay within about -10 to +3 pp of unedited in both models; every paired interval includes 0 or touches it at 0. Reversed names fall by about 50 pp to the empty floor. So the insensitivity to wording and language holds at 2 hops; the content (entity strings) is what is read.
- 3 hops left forced: edits within -10 to 0 pp, but baseline is already near floor, so uninformative on wording.
- Continue mode: Inkling same pattern at 2 and 3 hops (edits within -13 to +3 pp; the largest drop, full Spanish at 3 hops, comes with 6 unparsed). Qwen32b: not interpretable (parse failures).

## Caveats
n=30 items per cell (so intervals are about +/-15 pp); same items across arms; k=6-8 only; one trace per item. Items with a cut at 2 and 3 hops both available (30 per model, round-robin over k). Qwen32b translated all prefixes (including for Inkling). es_dict was the last arm run; all 1320 jobs completed, 0 errors. Cut lies sometimes in a copied fact list rather than derived steps (not filtered). Parse = first "Answer: X" in the output.

## Reproduce
`OPENROUTER_API_KEY=placeholder python -m src.cot.ext.twohop run && python -m src.cot.ext.twohop analyze`  (rows.jsonl.gz, twohop.csv, fig_twohop.png in this folder)
