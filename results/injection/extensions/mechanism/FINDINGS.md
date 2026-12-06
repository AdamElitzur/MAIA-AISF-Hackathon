# Mechanism of the mid-chain deficit: the model has not re-anchored the question

**Headline.** The deficit comes from the prefix, not from the items' later hops: the same last 3 hops asked as a fresh question are answered 100% (Inkling, 105/105) and 81% (Qwen3-32B, 91/113) against 62% and 49% from the cut trace, and one written sentence that restates the question from the current entity recovers almost all of it (Inkling 48/50, Qwen 40/52).

Route `or_text_prefill` (OpenRouter assistant prefill, not exact token replay), Inkling 2 Mini @PrimeIntellect, Qwen3-32B @DeepInfra, temperature 0, seed 0. Cells = correct full-CoT traces on k = 5–8 items cut after hop j with 3 or 4 hops left: 431 cells (Inkling 205, Qwen 226; 120 items). 2,665 new calls, 0 API errors. Unparsed answers count as wrong.

## 1–2. What the model is given before the answer (correct / n; same cells in every row)

| condition | Inkling, 3 left | Inkling, 4 left | Qwen, 3 left | Qwen, 4 left |
| --- | --- | --- | --- | --- |
| cut mid-sentence at hop-j entity (original result) | 65/105 (62%) | 43/100 (43%) | 55/113 (49%) | 38/113 (34%) |
| cut at end of that sentence | 23/105 (22%)* | 24/100 (24%)* | 53/113 (47%) | 35/113 (31%) |
| sentence cut + "So far: <hop-j description> is <entity>." | 26/105 (25%)* | 19/100 (19%)* | 41/113 (36%) | 28/113 (25%) |
| ONLY that restatement, no reasoning history | 77/105 (73%) | 55/100 (55%) | 59/113 (52%) | 44/113 (39%) |
| fresh (k−j)-hop question from chain[j], CoT prompt + forced readout | 104/105 (99%) | 86/100 (86%) | 94/113 (83%) | 55/113 (49%) |
| fresh (k−j)-hop question from chain[j], immediate answer | 105/105 (100%) | 90/100 (90%) | 91/113 (81%) | 57/113 (50%) |

Fresh immediate minus cut trace, item-clustered bootstrap 95% CI: Inkling +38 points [30, 48] and +47 [37, 58]; Qwen +32 [22, 43] and +17 [7, 27]. Restatement-only minus cut trace: Inkling +11 [4, 19] and +12 [4, 20]; Qwen +4 [−6, 14] and +5 [−4, 15]. Wilson intervals for every cell are in `by_condition.csv`.

\* Inkling does not accept the forced readout after a completed sentence: 60/105 and 42/100 sentence-cut outputs (59, 47 with the restatement) are "Answer: <letter>. Need determine …", i.e. it keeps reasoning. Among parsed answers accuracy is 51% and 41%, close to the mid-sentence cut. Qwen has 2 unparsed at the sentence cut (47% vs 49%), so the mid-sentence ending is not the cause of the deficit.

## Reduction sentence (3 hops left, even-numbered items, same cells across rows)

| prefix | Inkling | Qwen3-32B |
| --- | --- | --- |
| cut trace, mid-sentence | 33/50 (66%) | 23/52 (44%) |
| restatement only | 37/50 (74%) | 23/52 (44%) |
| restatement + "So the question reduces to: <fresh sub-question>" | 48/50 (96%) [87, 99] | 40/52 (77%) [64, 86] |
| fresh sub-question, immediate | 50/50 (100%) | 43/52 (83%) |

## 3. Continue from the cut, then force (same cells, 3 hops left)

| new words allowed | Inkling acc | later hops written | Qwen acc | later hops written |
| --- | --- | --- | --- | --- |
| 0 | 33/50 (66%) | 0 | 23/52 (44%) | 0 |
| 8 | 29/50 (58%; 10 unparsed) | 0.72 | 20/52 (38%) | 0.04 |
| 25 | 42/50 (84%) | 2.46 | 37/52 (71%) | 0.65 |
| ≤100 tokens (62 / 68 words) | 45/50 (90%) | 2.78 | 52/52 (100%) | 2.60 |

By later hop entities actually written (rows pooled over budgets): Inkling 0 → 5/19, 1 → 30/43, 2 → 6/9, 3 → 75/79; Qwen 0 → 31/71, 1 → 24/31, 2 → 22/22, 3 → 32/32. Accuracy returns as hops are written, about 60–70 words for all three.

## Reading (inference, not measured directly)

- The three hops are within silent reach (fresh question). What fails is using a written intermediate as the new start of a k-deep nested question: stating the entity alone gives 73% / 52%, stating the shortened question gives 96% / 77%. The cost follows the depth of the question still to be parsed, not the hops left.
- Reasoning history adds a smaller cost for Inkling (restatement-only beats the cut trace by 11–12 points) and none detectable for Qwen.
- Qwen's fresh 3-hop sub-question is 81%, not the 29/30 of native 3-hop items, and 50% at 4 hops (24/30 native): these sub-questions sit in 20–32 facts and use later relations, so part of Qwen's gap is item context, about 16 of 48 points at 3 hops.

## 4. Wrong picks

Options are chain endpoints, so "stopped one hop early" is not observable. Inkling's wrong picks on cut traces are B or C in 75/97 (gold is B or C in 102/205 cells), the same letter prior as its immediate answers; Qwen's are spread (A 39, B 21, C 36, D 35 of 133). `error_letters.csv`.

## Caveats

- One synthetic family, two models, text route; prefix is reply-channel text. Rows from one item (2 cuts) are not independent. Sub-question wording was checked by hand on 3 items; the restatement is our text, not the model's. With the restatement after a sentence cut Qwen also leaves 29 and 17 answers unparsed. Agent D found that some Inkling entity-based cuts land in a verbatim fact list, not a derived step; that affects the three cut-trace rows for Inkling, not the restatement or fresh-question rows, which use no trace text.
- Underpowered: reduction and continuation arms (50–52 cells per model, 3 hops left only); per-k splits (14–30 per cell, `by_k.csv`); "2 later hops written" for Inkling (n = 9). Word budgets are word truncations of one ≤100-token continuation, not separate token-limited runs. Budget was ~2,500 calls; 2,665 were made (the reduction arm was added after the first results).

## Reproduce
    OPENROUTER_API_KEY=... python -m src.cot.ext.mechanism run && python -m src.cot.ext.mechanism analyze

Rows `rows.jsonl.gz` (2,563). Tables `by_condition.csv`, `reduce_subset.csv`, `continuation.csv`, `by_k.csv`, `error_letters.csv`. Figure `fig_mechanism.png`.
