# Remaining hops: written and unwritten hops are not interchangeable

**Headline.** A model that answers a 3-hop question without reasoning 97–100% of the time gets only 49–62% when it has to finish the last 3 hops of a longer chain it started writing. Finishing a partly written chain costs more than starting a short one.

Route `or_text_prefill` (OpenRouter assistant prefill, text-conditioned, not exact token replay). Inkling 2 Mini @PrimeIntellect (3 passes) and Qwen3-32B @DeepInfra, temperature 0, seed 0. Synthetic items k = 4–8, 30 per k, 150 items, 1,981 forced-answer calls, 0 API errors, 19 unparsed answers counted as wrong.

**Method.** Take each correct full-CoT trace. Cut it right after the first mention of the hop-j entity, keeping only cuts whose prefix names no later chain entity. Close the reasoning with the harness's forced readout and score the letter. "Hops left" is k − j. The comparison is the immediate answer on an item with that many hops.

## Accuracy by hops left unwritten (k = 5–8 pooled, j ≥ 1)

| hops left | Inkling, cut trace | Inkling, immediate | Qwen3-32B, cut trace | Qwen3-32B, immediate |
| --- | --- | --- | --- | --- |
| 1 | 104/119 (87%) | 30/30 | 111/113 (98%) | 30/30 |
| 2 | 88/105 (84%) | 30/30 | 91/113 (81%) | 30/30 |
| 3 | 65/105 (62%) [52, 71] | 30/30 | 55/113 (49%) [40, 58] | 29/30 |
| 4 | 43/100 (43%) [34, 53] | 28/30 | 38/113 (34%) [26, 43] | 24/30 |
| 5 | 30/85 (35%) | 23/30 | 27/83 (33%) | 10/30 |
| 6 | 13/58 (22%) | 14/30 | 21/60 (35%) | 12/30 |
| 7 | 7/29 (24%) | 6/30 | 7/30 (23%) | 8/30 |

Brackets are 95% Wilson intervals over rows; rows from one item are not independent, so read them as slightly too narrow. Chance is 25%.

## Control: the readout is not the cause

With an empty prefix (j = 0) the forced readout reproduces the immediate answers: Inkling 28, 22, 10, 6, 5 of 30 at k = 4–8 against 28, 23, 14, 6, 6 immediate; Qwen 24, 10, 10, 10, 6 against 24, 10, 12, 8, 7.

## Fixed k = 8, by hops written (correct / n)

| hops written j | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Inkling | 5/30 | 7/29 | 7/30 | 12/30 | 15/30 | 20/29 | 26/30 | 29/30 | 29/30 |
| Qwen3-32B | 6/30 | 7/30 | 13/30 | 10/30 | 9/30 | 13/30 | 22/30 | 29/30 | 30/30 |

Qwen needs all but the last one or two hops written. Inkling degrades more gradually and is ahead at 3–5 hops left.

## Reading

- The capacity measured from immediate answers (`../capacity/`: half-way point 5.4 hops for Inkling, 4.35 for Qwen) overstates what the model can do silently once it is mid-chain. From a cut trace the half-way point is roughly 3 hops left for both models.
- For monitoring this is the favourable direction: on these items a model that has begun reasoning aloud cannot skip more than the last one or two steps without losing accuracy.
- It agrees with the e4 tab's result on Adam's items that a forced readout follows a false entity only when it is the last written intermediate.

## Caveats

- One synthetic item family, 30 items per k, two models, text route. The prefix is text in the reply channel, which may differ from the model's own reasoning channel.
- The cut ends mid-sentence at an entity name. A cut at a sentence boundary, and a continuation with a small token budget, are the next controls.
- Inkling at 0–1 hops left is 87%, below Qwen's 95–98%; at k = 8 it is 29/30, so the shortfall sits in the shorter chains and is not yet explained.
- Cut coverage is 1,981 of 2,100 possible (prefixes that already named a later entity are dropped).

## Reproduce

    OPENROUTER_API_KEY=... python -m src.cot.ext.remaining_hops run
    python -m src.cot.ext.remaining_hops analyze

Rows: `rows.jsonl.gz` (1,981). Tables: `by_remaining.csv`, `by_k_j.csv`. Figure: `fig_remaining_hops.png`.

## Correction (20:09 UTC): fact-list cuts

Agent D found that some cut prefixes are a restatement of the fact list in which the hop-j entity appears before the model has derived the earlier hops. Splitting rows by whether the prefix names every chain entity up to hop j (k = 5–8, j ≥ 1):

| hops left | Inkling, derived | Inkling, fact-list | Qwen3-32B, derived | Qwen3-32B, fact-list |
| --- | --- | --- | --- | --- |
| 0 | 93/98 | 11/22 | 113/113 | 1/7 |
| 1 | 90/96 | 14/23 | 111/113 | none |
| 2 | 81/91 | 7/14 | 91/113 | none |
| 3 | 61/95 (64%) | 4/10 | 55/113 (49%) | none |
| 4 | 43/97 (44%) | 0/3 | 38/113 (34%) | none |

The headline is unchanged on derived cuts. The fact-list cuts explain the Inkling shortfall at 0–1 hops left noted in the caveats (94–95% on derived cuts). Use the derived-only numbers.
