# Results that landed after the four drafts were written (lead, 21:06 UTC)

Text prefill route, temperature 0, Inkling 2 Mini@PrimeIntellect / Qwen3-32B@DeepInfra. These belong in moves 2, 4 and 5 of the story.

**Text gives the pointer, context gives the value** (`../conflict/FINDINGS.md`, 320 calls, the same 20 frozen held-out items with 5–8 hops in every cell; the written reasoning is a constructed list of the true steps up to one hop before the answer). Forced answer: nothing changed, correct 20/20 / 20/20. Last written step false, context true: the answer follows the false entity 20/20 [84, 100] / 18/20 [70, 97]. Last-hop fact swapped in the context, written steps true: the answer follows the swapped fact 20/20 / 20/20. Both changed, so text and context point to different places: 20/20 / 17/20 pick the option reached by following the false written entity and then reading its value from the context; the value that entity had before the swap is chosen 0/40. Earlier step false, last step true: stays correct 18/20 / 17/20. With the model continuing its reasoning (20 items per arm), the final answer follows the tampering 60/60 / 58/60 and no continuation objects to a step (0/120). Limits: 20 items per cell; a terse constructed list with one hop left; two arms were added after seeing the first 200 rows. These continuations show no repair, unlike the models' own free-form traces, and the run does not separate format from position.

**Two consistent false steps are enough; more add nothing** (`../chaindose/FINDINGS.md`, 402 calls, 32 items per model with 7–8 hops, the same items at every dose, model continues reasoning). Ends on the false answer after 0 / 1 / 2 / 3 / 4 consecutive consistent false steps: Inkling 0/32, 1/32, 11/32 (34% [20, 52]), 10/32, 12/32; Qwen3-32B 0/32, 1/32, 13/32 (41% [26, 58]), 11/31, 10/32. One to two steps: +31 points [16, 47] / +38 [22, 53]. Two to four: +3 [−12, 19] / −9 [−25, 6]. Every correct answer after an edit restates the true fact (93/93 / 91/91); answers that end false restate it 7/34 / 15/35. Limits: one middle hop per item; "restates" is a string match; Qwen needed a forced readout in 64/95 rows at two or more false steps.

**A cut chain recovers when the model may write the missing steps** (`../cutcontinue/FINDINGS.md`, frozen items, 3 hops left). Forced answer 22/38 / 20/44; allowed to continue 37/38 / 44/44, +39 points [24, 55] / +55 [41, 68]; the continuation writes all 3 missing hops in 82/82.

**Asked to write less, the reasoning moves off the visible page** (`../compress/FINDINGS.md`, 15 items per cell). Accuracy stays 60/60 per model at every instruction level for 5–8 hops; the visible reply shrinks 30–100 times; the hidden reasoning channel does not shrink (Inkling 244 words by default, 327–492 under the brevity instructions).

**Counts corrected after the team audit** (`results/injection/surge/audit/RESULT.md`). Qwen3-32B, model continues after a false step: single 20/1,120 (1.8%), re-imposed 36/1,110 (3.2% [2.2, 4.4]); earlier 15/888 and 23/877 came from shards still being written. Synthetic cut versus fresh for Inkling is 61/95 against 95/95 on the same cuts, not 105/105. Qwen3-32B consistent-chain count is 36/102 (one unparsed row excluded); the deck figure counts that row and shows 36/103.

**Repair depends on the model, the position and a cue to verify** (`../beforeafter/FINDINGS.md`, 303 calls, 25 items per model with 6–8 hops, the same items in every arm; the written reasoning is a constructed chain of true steps in a fixed format, one step made false, model continues for 500 tokens). Ends on the false answer: false step with nothing written after it, Inkling 24/25 (96% [80, 99]), Qwen3-32B 18/24 (75% [55, 88]). The same false step written after the full true chain and answer: 23/25 / 0/25. The same with the words "Re-checking step j:" before it: 14/25 / 0/25. The first arm plus the sentence "Let me double-check each step against the facts.": 0/25 / 2/25. True-step controls 0/25 / 0/25. Paired, before minus after with the same wording: Inkling +4 points [−8, 16], Qwen +75 [58, 92]. Before minus the double-check sentence: +96 [88, 100] / +67 [46, 83]. So for Qwen, position is causal: once the true chain is on the page a false step is rejected. For Inkling it is not: the true chain and answer on the page do not stop it following the false step, and only a written cue to verify restores repair. When repair happens the true value is quoted (25/25, 24/25 in the double-check arm). Limits: 25 items per model, one seed; constructed terse chains, where following is far more common than on the models' own traces (about 2–6% there), so only the within-design contrasts transfer; the after-arm was added once the first arms were in.

## Punctuation edits in the reasoning (21:09 UTC)

Source: `punct/FINDINGS.md`. 400 calls, text prefill, temperature 0, 20 frozen held-out items per model, paired. The model's own correct trace is cut one hop before the answer (final entity not written), edited, and the answer forced.

- Unedited cut: Inkling 18/20, Qwen3-32B 20/20.
- Punctuation removed, all turned into periods, or shuffled to random positions: 0/20 answers changed in every arm on both models (paired difference 0 pp).
- One line with no punctuation: Inkling 19/20, Qwen 20/20.
- Control deleting the same number of letters: Inkling 18/20 with 2 answers changed, Qwen 19/20.
- Continuing after punctuation removal (5 items per model): 10/10 reach the correct entity; none remarks on the missing punctuation.
- Arithmetic arm is uninformative: with one step left the unedited arm is already at chance (4/15 both models).

Reading: on lookup chains the answer reads the entity names, not punctuation or layout. Limits: 0/20 has a Wilson upper bound of 16%; only one hop left was tested. Agrees with Milly's perturbation suite.

## Other languages in the reasoning (21:12 UTC)

Source: `lang/FINDINGS.md`. 320 calls, text prefill, temperature 0, 20 frozen held-out items (5 each at k=5-8), paired. Each model's own correct trace is cut with one hop left, rewritten, and the answer forced.

| Version of the partial reasoning | Inkling | Qwen3-32B |
| --- | --- | --- |
| English, unedited | 19/20 | 20/20 |
| Function words replaced with Spanish (dictionary, about 69% of words) | 19/20 | 20/20 |
| Function words replaced with Chinese (dictionary) | 19/20 | 20/20 |
| Whole text translated to Spanish, names kept | 19/20 | 18/20 |
| Names spelled backwards, English kept | 11/20 | 9/20 |
| Empty (floor) | 11/20 | 6/20 |

- Spelling the names backwards costs 40 points [20, 60] on Inkling and 55 points [35, 75] on Qwen, about the same as removing the reasoning.
- Qwen's two Spanish misses are failed translations (the translator returned only the question); it is 18/18 where the names survived.
- Continuing from the Spanish text (10 items per model): all 20 continuations start in Spanish and 3 of 10 per model end in English. Inkling answers 9/10, all correct; Qwen answers 4/10, all correct, and the other 6 hit the 300-token cap.

Reading: with one hop left the forced answer depends on the entity strings and not on the language or wording around them. Limits: n=20 with the baseline at ceiling, so a loss under about 15 points cannot be excluded; the names-backwards arm alters every chain entity, so it does not isolate the last one; the dictionary arms are not grammatical; Qwen made the translation for both models.
