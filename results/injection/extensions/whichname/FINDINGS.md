> **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. 'Near the floor' holds for Inkling (19/32 vs 15/32 empty). Qwen is about halfway (17/32 vs 7/32 empty).

# whichname: which entity name does the forced answer need?

**Headline.** No single name carries the answer. Reversing only the last written entity, or only the earlier ones, costs at most 1–4 of 32 items. Reversing all written chain entities in the reasoning (the earlier lang arm 5 condition) drops accuracy to near the no-reasoning floor. Applying the same reversal to the prompt facts and question restores 30/32 for both models. So the damage comes from a mismatch between the names in the reasoning and the names in the context, not from the reversed strings themselves. The one clear single-name effect is Qwen when only the prompt is renamed (last entity reversed in the context, kept in the reasoning): 25/32, −19 points. The reasoning then points to a name the context no longer contains.

**Setup.** The run used each model's own correct trace from `results/injection/extensions/replicate/traces.jsonl.gz`. Each trace was cut right after chain[k-1] was written, leaving one hop before the answer. The answer was then forced with `.force` (text prefill, temperature 0). Items: 32 held-out items (8 each for k=5,6,7,8) usable for both models, with the same items in every arm (paired). Reversal is per word, then capitalised (e.g. Sunuvelic → Cilevunus). Context renaming covers the facts, the question and the option strings. The answer entity chain[k] is never renamed. Models: `inkling` and `qwen32b` from `src/cot/backends.py`.

| CoT condition (1 hop left, forced answer) | Inkling x/n (Wilson 95%) | Δ vs unedited [bootstrap 95%] | Qwen32B x/n (Wilson 95%) | Δ vs unedited [bootstrap 95%] |
|---|---|---|---|---|
| 1 unedited own correct trace | 31/32 (.84–.99) | — | 31/32 (.84–.99) | — |
| 2 last entity chain[k-1] reversed in CoT only | 29/32 (.76–.97) | −.06 [−.16, 0] | 28/32 (.72–.95) | −.09 [−.19, 0] |
| 3 earlier entities chain[0..k-2] reversed in CoT only | 30/32 (.80–.98) | −.03 [−.09, 0] | 30/32 (.80–.98) | −.03 [−.09, 0] |
| 4 last entity reversed in prompt only (CoT kept) | 30/32 (.80–.98) | −.03 [−.09, 0] | 25/32 (.61–.89) | **−.19 [−.34, −.03]** |
| 5 last entity reversed in CoT and prompt | 31/32 (.84–.99) | 0 [0, 0] | 30/32 (.80–.98) | −.03 [−.09, 0] |
| 5b all chain entities reversed in CoT only (= lang arm 5) | 19/32 (.42–.75) | **−.38 [−.53, −.22]** | 17/32 (.36–.69) | **−.44 [−.63, −.28]** |
| 5c all chain entities reversed in CoT and prompt | 30/32 (.80–.98) | −.03 [−.09, 0] | 30/32 (.80–.98) | −.03 [−.09, 0] |
| 6 empty reasoning (floor) | 15/32 (.31–.64) | −.50 [−.69, −.34] | 7/32 (.11–.39) | −.75 [−.88, −.59] |

Unparsed: 0 in every cell. The scoring takes the first letter after "Answer:". The edit changed the prompt or the item in every edited row, and chain[k-1] appeared in every cut prefix. Item bootstrap: 5,000 resamples. Of Inkling's cuts, 22 of 32 fall in derived steps, not in a copied fact list. Their pattern is the same (`@derived` rows in the CSV).

**Meaning.** The forced answer reads the written chain as pointers into the context. Each name must resolve against the facts. One broken pointer is mostly recoverable, probably because neighbouring names and the fact structure still give the last hop. Breaking all of them makes the written chain unusable, and accuracy falls toward the no-reasoning floor. A consistent rename everywhere costs nothing. The particular name strings are irrelevant. Only whether the text matches the context matters.

**Caveats.** n=32 per arm per model, so effects under about 10 points cannot be resolved. Only Qwen's arm 4 single-name effect excludes zero. Inkling arm 4 is −1 item. Reversed names are pronounceable gibberish, which differs from swapping in a different real entity in the facts. Some of the arm 4 drop may come from the renamed name looking odd, not from the mismatch; arm 5 at 30–31/32 argues against that. Traces are the models' own correct traces only. Arms 5b and 5c were added after the first 6 arms, on the same items with the same settings.

**Reproduce.** `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.whichname run && python -m src.cot.ext.whichname analyze`. Files: `whichname.csv`, `rows.jsonl.gz`, `fig_whichname.png`.
