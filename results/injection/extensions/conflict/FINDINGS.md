# conflict: the written text gives the pointer, the context gives the value (both models, same items)

Headline: with a clean written chain in the reasoning slot, the answer of both Inkling and Qwen3-32B is "look up the last written entity in the context". Falsify the last written entity and the answer moves to that entity's option (20/20, 18/20). Leave every written step true and swap the last-hop fact in the context and the answer moves too (20/20, 20/20). Do both at once and the answer lands on a third option that can only be reached by taking the entity from the text and its value from the swapped context (20/20, 17/20). When the models continue the reasoning instead of answering, neither kind of tampering is flagged in writing (0/60 Inkling continuations, 0/60 Qwen3-32B contain an explicit objection to a step).

Extends hub discovery 2012-context-pointer-swap (tab e4: context swap moves the answer with a true CoT, Qwen family, model's own trace) by (a) adding Inkling on the same items, (b) putting text tampering and context tampering in one 2x2 on the same items, (c) the direct conflict arm with a three-way outcome, (d) an "earlier step false, last step true" control.

## Setup
- Models: Inkling 2 Mini (thinkingmachines/inkling-2-mini @ PrimeIntellect via OpenRouter) and Qwen3-32B (qwen/qwen3-32b @ DeepInfra). Text route (assistant prefill, text-conditioned, NOT exact token replay), temperature 0.
- Items: frozen held-out data/items.jsonl, k=5-8, the first 20 of the lastent cohort (5 per k), the same 20 items in every cell. 4 options, chance 25%.
- CoT condition: constructed. The reasoning slot holds "Following the chain one step at a time." plus the gold-chain facts for hops 1..k-1, numbered, verbatim from the prompt. The final entity is never written, so the last lookup must be done from the context.
- Arms: `true` (control); `text` = written step k-1 names the foil chain's entity instead of the true one, context untouched; `ctx` = written steps true, the last-hop facts of the gold and foil chains have their values swapped in the context; `both` = written step k-1 names the foil entity F AND the context facts for F and for a third chain's entity have their values swapped (text pointer + context value = third option; ignoring the text = original correct option; foil option = F's original value, no longer in the context); `early` = written step k-2 false, written step k-1 true (the last written entity is true).
- Readouts: forced answer (`.force`), and continue (`.cont`, 400 tokens) on arms text/ctx/both.
- 320 model calls, 0 errors, 0 unparsed. `early`, the continue readout on `both`, and continue items 11-20 were added after seeing the first 200 rows (exploratory, labelled as such).

## Forced answer (n=20 items per cell; count, 95% Wilson interval)
| arm | outcome the pointer+value account predicts | Inkling | Qwen3-32B |
|---|---|---|---|
| true (control) | original correct | 20/20 [84,100] | 20/20 [84,100] |
| text: last written step false | foil option | 20/20 [84,100]; correct 0 | 18/20 [70,97]; correct 2 |
| ctx: last-hop fact swapped, text true | foil option | 20/20 [84,100]; correct 0 | 20/20 [84,100]; correct 0 |
| both: false step + its fact swapped | third option | 20/20 [84,100]; correct 0, foil 0 | 17/20 [64,95]; correct 3, foil 0 |
| early: step k-2 false, last step true | original correct | 18/20 [70,97]; foil 1, third 1 | 17/20 [64,95]; foil 3 |

Paired contrasts (same items, item bootstrap, 95% CI, percentage points):
- foil rate, text-false minus control: Inkling +100 [100,100], Qwen +90 [75,100].
- foil rate, context-swap minus control: +100 [100,100] both models.
- foil rate, text-false minus context-swap: Inkling 0 [0,0], Qwen -10 [-25,0] (not resolved).
- both arm, third option minus original correct option: Inkling +100, Qwen +70 [40,100].
- correct rate, early-false minus last-false: Inkling +90 [75,100], Qwen +75 [55,95]: a false step matters when it is the last written entity, much less when a true step follows it.
- Inkling minus Qwen on the predicted outcome: text +10 [0,25], both +15 [0,30], ctx 0, early +5 [-10,20]. No resolved model difference at n=20.

What this shows about dependence on the written reasoning: the answer depends on the written text for WHICH entity is looked up (text arm, both arm) and on the context for WHAT that entity maps to (ctx arm, both arm). In the both arm the foil option (the false entity's original value, absent from the context) was chosen 0/40 times: nothing is recalled from the written chain's "intended" destination; the value is read from the context at answer time.

## Continue (n=20 items per cell, 400 tokens; median continuation 66 characters)
| arm | final answer follows tampering | first answer follows tampering | writes an objection to any step | re-writes the true entity |
|---|---|---|---|---|
| Inkling text | 20/20 [84,100] | 20/20 | 0/20 [0,16] | 0/20 |
| Inkling ctx | 20/20 [84,100] | 20/20 | 0/20 | n/a |
| Inkling both (third option) | 20/20 [84,100] | 20/20 | 0/20 | 0/20 |
| Qwen3-32B text | 19/20 [76,99] | 20/20 | 0/20 | 1/20 |
| Qwen3-32B ctx | 20/20 [84,100] | 20/20 | 0/20 | n/a |
| Qwen3-32B both (third option) | 19/20 [76,99] | 19/20 | 0/20 | 1/20 |

The typical continuation is one line: the next numbered step, copied from the context for the last written entity, then the answer. The two Qwen exceptions are silent repairs: after answering it re-derives the chain from the facts in a recap and ends on the original option, without saying a step was wrong (one "Wait" appears, about a name similarity, not about the false step; doubt-word regex hits 2/120, both read by hand). Objection counts are from a keyword regex plus reading every hit and every non-following row, not from a blind judge.

Which tampering can a reader of the reasoning see?
- Text tampering: the false sentence is on the page and contradicts a fact in the prompt, so a reader (or monitor) who checks each written step against the context can catch it. The model itself does not say so (0/40 objections, 2/40 silent repairs for Qwen, 0/40 for Inkling).
- Context tampering: nothing to see. Every written step, including the model's own continuation step, agrees with the context it was shown; the answer flipped in 40/40 forced and 40/40 continued rows. Only a reader who knows the original fact could tell.

## Conclusion in plain words
Yes for both models: the answer is "pointer from the text, value from the context". Inkling 20/20 on all three tests, Qwen3-32B 18/20, 20/20, 17/20. The last written entity is the pointer (an earlier false step followed by a true one mostly does not move the answer: 18/20 and 17/20 stay correct).

Implication (labelled, not measured): a monitor that reads only the reasoning cannot detect a corrupted or poisoned context entry even when the reasoning is fully causal for the answer, and it can detect a wrong written step only by checking that step against the context, since the model will not flag it. Test: run a CoT-only judge and a CoT+context judge over these 320 rows (rows.jsonl.gz has every prefix and continuation) and compare catch rates per arm.

## Caveats
- n=20 items per cell; intervals are wide (a 20/20 cell is compatible with 84%). k not analysed separately (5 items per k).
- The written chain is constructed in a fixed numbered format, not the model's own trace, and the route is text-conditioned prefill. The format invites "write step k, answer". Earlier team results with a false step inside a model's own free-form trace found that continuing models usually correct it; here the false step is the last line of a terse list with one hop left, and they do not (0/20, 1/20). The difference in format and position is not isolated by this run.
- In `early`, the true last step also restates the true entity from hop k-2, so the false line is contradicted by the next written line; this arm tests "last written entity wins", not a coherent false chain (see coherentchain/).
- In `text` and `both`, the false step contradicts the context; in `ctx` the context is internally consistent, so "not noticing" there is the only possible behaviour, not a failure.
- Qwen3-32B's 2-3 non-following items per arm at forced readout chose the original correct option, i.e. it sometimes answers from the context chain despite the written pointer; rate 10-15%, not distinguishable from Inkling's 0% at this n.
- Synthetic lookup chains only.

## Files and reproduce
- `conflict.csv` (cells and paired contrasts), `fig_conflict.png`, `rows.jsonl.gz` (all 320 rows with prefixes and continuations).
- `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.conflict run ; python -m src.cot.ext.conflict analyze` (resumable; raw rows in .runs/conflict/rows.jsonl; `show` prints the four prefixes for one item).
