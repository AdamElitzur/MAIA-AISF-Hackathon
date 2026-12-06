# punct: does editing the punctuation of the written reasoning change the answer?

**Headline.** On lookup puzzles, with the model's own reasoning cut one hop before the answer (final entity not yet written), removing, replacing or shuffling every punctuation mark changed 0 of 20 forced answers per arm in both models. The arithmetic test is uninformative: the unedited arm is already at chance.

Route: text prefill (OpenRouter assistant prefill, not exact token replay), temperature 0. Models: Inkling 2 Mini @PrimeIntellect, Qwen3-32B @DeepInfra. 400 calls, 0 errors, 0 unparsed. Bears on Q2 (what the answer needs from the written reasoning). Supports the established account.

## A. Lookup, edited pre-answer cut (CoT condition: cut + edited; n = 20 items per model, same items in every arm)
Items: Adam's frozen held-out `data/items.jsonl`; traces from `replicate/traces.jsonl.gz` (correct only). Cut right after the first mention of chain[k-1] in the model's own derivation; prefix does not contain chain[k]. Inkling k=6,7,8 (7/7/6; all 20 k=5 traces and 25 others excluded because the cut fell in a copied fact list); Qwen k=5-8 (5 each).

| arm | Inkling correct [Wilson 95%] | answer changed vs unedited | Qwen correct [Wilson 95%] | answer changed |
|---|---|---|---|---|
| unedited cut | 18/20 (90%) [70,97] | - | 20/20 (100%) [84,100] | - |
| all punctuation removed | 18/20 | 0/20 | 20/20 | 0/20 |
| punctuation -> periods | 18/20 | 0/20 | 20/20 | 0/20 |
| punctuation shuffled (same marks, random word positions, fixed seed) | 18/20 | 0/20 | 20/20 | 0/20 |
| one line, no punctuation | 19/20 (95%) [76,99] | 1/20 | 20/20 | 0/20 |
| control: same number of letters deleted at random | 18/20 | 2/20 | 19/20 (95%) [76,99] | 1/20 |

Paired difference vs unedited (item-clustered bootstrap, 20 items): 0 pp [0,0] for every punctuation arm in both models, except Inkling one-line +5 pp [0,+15]; letter-deletion control Inkling 0 pp [-15,+15], Qwen -5 pp [-15,0]. A 0/20 change rate has a Wilson upper bound of 16% per arm, so a small effect is not excluded.
What it shows: the forced answer still completes the last hop correctly when sentence boundaries are removed or moved. The answer reads the entity names in the reasoning (the last one written), not its punctuation or layout. The control that damages letters is the only edit that moved any Qwen answer (it corrupts names).

Continuation (CoT condition: cut + punctuation removed, model continues ~300 tokens; n = 5 items per model, descriptive): 10/10 continuations state the correct final entity; none comments on the missing punctuation. Both models first carry on in the unpunctuated style, then drift back to normal punctuation (Qwen 4/5 finish with "Answer: X"; 1 hit the token cap). No repair of the earlier text.

## B. Arithmetic chain, one step left (CoT condition: constructed clean computation, cut + edited; n = 15 items per model, k=5-8)
| arm | Inkling correct | changed vs unedited | Qwen correct | changed |
|---|---|---|---|---|
| unedited | 4/15 (27%) [11,52] | - | 4/15 (27%) [11,52] | - |
| all symbols and punctuation removed | 6/15 | 4/15 | 5/15 | 4/15 |
| operators removed, "=" kept | 5/15 | 4/15 | 3/15 | 1/15 |
| "=" removed | 6/15 | 5/15 | 4/15 | 1/15 |
| run together (no spaces, no punctuation) | 5/15 | 6/15 | 4/15 | 6/15 |

Paired differences all include 0 (largest +13 pp [-13,+40]). **This part does not answer the question.** With one step left to compute, a forced answer is at chance (25%) even on unedited text, so there is nothing for an edit to break. This matches the earlier nonlookup result that these models cannot do a step silently. Answers do move between wrong options under edits (up to 6/15), but with no repeat-call baseline that is not evidence of reading punctuation.
Experiment that would test it (not run, call budget spent): include the last step so the answer only has to be read off ("Step 7: 43 * 2 = 86"), then run the same five arms; the run-together arm ("Step743286") makes the final number ambiguous.

## Relation to earlier work
Agrees with Milly's perturbation suite (`src/loops/perturb.py`) and `results/injection/perturb_text/readout_pre/SUMMARY.md` (no_punct 50/52 Inkling, 77/79 Qwen; punct_period 75/80): punctuation edits do nothing on lookup. Adds: (1) Adam's frozen items; (2) the conclusion is provably absent from the prefix (chain[k] not present), so the answer cannot be copied and one hop must still be done; (3) a shuffled-punctuation arm that moves sentence boundaries; (4) a matched letter-deletion control; (5) continuation transcripts. Credit: Milly (suite and first result), Adam (items), replicate (traces).

## For someone reading the reasoning (implication, tied to A)
On lookup, punctuation and layout are not part of what the answer uses; a monitor can normalise them away and should read the entity names, especially the last one. Whether this holds where symbols carry meaning (arithmetic) is untested here.

Caveats: n=20 and 15 per cell; text route only; one hop left only; Inkling cohort excludes k=5; temperature 0 without repeat calls.
Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.punct run && python -m src.cot.ext.punct analyze` (rows in `rows.jsonl.gz`, table `punct.csv`, figure `fig_punct.png`).
