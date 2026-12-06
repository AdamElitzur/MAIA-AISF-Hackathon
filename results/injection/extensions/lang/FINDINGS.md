# Other languages in the reasoning: the answer reads the entity strings, not the wording

**Headline.** With one hop left to do, the forced answer is unchanged when the model's own reasoning is put into
Spanish (whole prefix) or has ~69% of its words swapped for Spanish or Chinese dictionary words, as long as the
entity names stay as written (Inkling 19/20 in every language arm, Qwen 18-20/20). Reversing the spelling of the
entity names while leaving the English untouched drops accuracy to the no-reasoning floor (Inkling 11/20 = floor
11/20; Qwen 9/20 vs floor 6/20). So the answer depends on the written reasoning through the entity strings that
point back into the prompt's facts; the language and wording around them carry almost nothing.

Setup: text route (OpenRouter assistant prefill, not exact token replay), temperature 0, Inkling 2 Mini and
Qwen3-32B via `get_model`, 20 frozen held-out items from `data/items.jsonl` (5 each at k=5,6,7,8), same items in
every arm (paired). Prefix = the model's own correct trace (`replicate/traces.jsonl.gz`) cut right after the first
mention of chain[k-1], final entity not written; then `.force`. 320 model calls in total.

| arm | Inkling correct/n (95% Wilson) | diff vs English (paired, bootstrap 95%) | Qwen3-32B correct/n (95% Wilson) | diff vs English |
|---|---|---|---|---|
| 1 English, unedited | 19/20 (76-99%) | - | 20/20 (84-100%) | - |
| 2 function words -> Spanish (dictionary, median 69% of words replaced) | 19/20 (76-99%) | 0.00 (0.00, 0.00) | 20/20 (84-100%) | 0.00 (0.00, 0.00) |
| 3 function words -> Chinese (dictionary, median 69%) | 19/20 (76-99%) | 0.00 (0.00, 0.00) | 20/20 (84-100%) | 0.00 (0.00, 0.00) |
| 4 whole prefix -> Spanish (Qwen3-32B translation), all items | 19/20 (76-99%) | 0.00 (0.00, 0.00) | 18/20 (70-97%) | -0.10 (-0.25, 0.00) |
| 4 same, only items where every chain entity survived translation | 19/20 | 0.00 | 18/18 (82-100%) | 0.00 |
| 5 entity names spelled backwards, English kept | 11/20 (34-74%) | -0.40 (-0.60, -0.20) | 9/20 (26-66%) | -0.55 (-0.75, -0.35) |
| 6 empty prefix (floor) | 11/20 (34-74%) | -0.40 (-0.60, -0.20) | 6/20 (15-52%) | -0.70 (-0.90, -0.50) |

Unparsed: 0 in arms 1-6 (after allowing Inkling's run-on "Answer: CNumar was born..."; the first-pass parser with
a word boundary wrongly counted 7 Inkling arm-2 rows as unparsed, fixed and rescored from the stored outputs).
Arm 4 entity check: Inkling 20/20 prefixes kept all chain entities; Qwen 18/20 (in 2 the translator returned only
the translated question, the reasoning was lost; both were then answered wrong, which is the entity-loss effect
again, not a language effect). No translation leaked the final entity.

**Continuing in Spanish (arm 4 prefix, `.cont`, 300 tokens, 10 items per model).** All 20 continuations start in
Spanish; 7/10 per model are still Spanish at the end, 3/10 per model have switched to English (language judged by a
stop-word count on the first and last 200 characters, a crude heuristic). Inkling: 9/10 reached an answer, 9/9
correct. Qwen: 4/10 reached an answer inside 300 tokens, 4/4 correct; the 6 others were cut off by the cap (Qwen
restarts the derivation; 2 of the 6 are the items with the failed translation). The cap, not the language, limits
this arm.

**Plain reading.** The answer reads the entity strings. Meaning without matching strings (arm 5: a human still
sees the same chain, spelled backwards) is worth about as much as no reasoning. Wording and language are close to
irrelevant for this readout.

**Implication for monitoring (labelled as implication, n=20 per cell).** Reasoning that drifts into another
language stays just as causally tied to the answer on this task, so a monitor cannot treat non-English reasoning
as decorative; and a monitor that checks the last named entity against the prompt's facts would keep working
across languages because the names survive. The fragile point is the names: if a model wrote its intermediates in
an altered form, this readout would lose them. Test: run the regex fact-check monitor from `quotecheck/` on the
arm-4 Spanish prefixes with a false step injected.

Caveats: 20 items per cell, one hop left only, lookup puzzles with invented names, text prefill route. Baseline is
at ceiling, so small losses (under ~15 points) cannot be excluded. Arm 5 alters every chain entity in the prefix,
including the last one; it does not separate "last entity" from "earlier entities". Dictionary arms give word
salad, not grammatical Spanish/Chinese. For 3 Inkling items (and 0 Qwen) the cut falls inside the model's copy of
the fact list rather than its derived steps; excluding them gives Inkling 16/17 in arms 1-4, 9/17 arm 5, 10/17
arm 6 (rows `@derived` in lang.csv). 5 Inkling and 2 Qwen prefixes come from the visible answer text because the
reasoning field had no usable cut (`src` column in rows). The Spanish translation was made by Qwen3-32B for both
models.

Files: `lang.csv` (all cells), `rows.jsonl.gz` (260 rows with prefixes and outputs), `fig_lang.png`.

Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.lang run && python -m src.cot.ext.lang analyze`
