# lastent: a single written entity name steers the forced answer, true or false

Headline: with the reasoning slot holding only ONE entity name, the forced answer is 90-100% correct when that name is the last chain entity (1 hop left), and it follows a FALSE name (a distractor chain's entity at the same depth) 77-100% of the time, far above the empty-slot rate; the forced readout treats the last written name as a pointer, regardless of support.

Route: text route (OpenRouter assistant prefill, not exact token replay), temp 0, forced answer (`.force`). Cohort: Adam's frozen held-out items data/items.jsonl, k=5-8, first 8,8,7,7 items per k (n=30 items; call cap 450 stopped the run before 12/k). Same 30 items in every cell. Models: Inkling 2 Mini (default provider), Qwen3-32B@DeepInfra, Qwen3-14B@DeepInfra. 0 unparsed, 0 errors. Chance 25%.

CoT condition: "minimal record": the written reasoning is one word (arms: e1 = chain[k-1], e2 = chain[k-2], e3 = chain[k-3], wrong = distractor-chain entity at depth k-1, empty = no reasoning text). Facts are in the prompt.

| model | empty | e3 (3 left) | e2 (2 left) | e1 (1 left) | wrong entity: correct / follows foil |
|---|---|---|---|---|---|
| Inkling | 15/30 [33,67] | 15/30 [33,67] | 24/30 [63,91] | 29/30 [83,99] | 3/30 / 23/30 [59,88] |
| Qwen3-32B | 8/30 [14,44] | 11/30 [22,55] | 20/30 [49,81] | 27/30 [74,97] | 2/30 / 25/30 [66,93] |
| Qwen3-14B | 4/30 [5,30] | 7/30 [12,41] | 17/30 [39,73] | 30/30 [89,100] | 0/30 / 30/30 [89,100] |

Cells show correct/n with 95% Wilson interval (%). Paired vs empty (item-clustered bootstrap, 95% CI, pp): e1 Inkling +47 [30,63], Qwen32 +63 [47,80], Qwen14 +87 [73,97]; e2 +30 [13,47], +40 [23,57], +43 [27,60]; e3 +0 [-10,10], +10 [-7,27], +10 [-7,27] (null at this n). Wrong entity vs empty: -40 [-60,-23], -20 [-37,-3], -13 [-27,-3].
Foil-followed baseline in the empty arm: 5/30, 7/30, 5/30. Wrong-entity arm: foil 23/30, 25/30, 30/30.

Reading (Q2/Q3): (a) The answer does not need the derivation text: one word, the entity one hop before the answer, recovers ~90-100% (a "reasoning" that shows no work). (b) It is read blindly: a false entity unsupported by any derivation pulls the answer to that entity's chain option in 77-100% of items, and below the empty baseline for correctness. (c) For a monitor: the last written entity is the answer-determining token; checking it against the prompt facts (quotecheck) is what matters, while prose around it is not needed. Caveat: this is a forced readout after a minimal record, not free generation; a model that continues reasoning re-reads facts and corrects false steps (~98% in the established false-step results), so this bounds forced-answer behaviour only.

Underpowered: n=30 items/cell, k not analysed separately; e3 effects not resolved; Inkling's empty arm at 50% (above chance) means its forced readout without text partly answers from the prompt. Not 12/k as requested (cap).

Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.lastent run && python -m src.cot.ext.lastent analyze` (code src/cot/ext/lastent.py; rows.jsonl.gz, lastent.csv here).
