# Told-drop: does telling the model its reasoning will be truncated protect the answer?

**Status: post-lock, exploratory.** Requested by Francesco after the 21:25 UTC run cutoff; not part of the locked results.

## Result

- **Inkling 2 Mini adapts, but there is little to protect on this route.** Told T25/T50, it talks about the deletion in 80/80 traces, moves its first explicit answer commitment ("Answer: X", "answer is X", "option X is") earlier, from 78% of the way through the trace (U) to 45% (T25) and 56% (T50) on average, and commits to the gold letter within the first 50% of words in 35/80 (T25) and 25/80 (T50) traces vs 1/80 untold (see correction below); it writes ~3x longer traces (U 270 words; T25 874; T50 963), mostly after the answer. Forced accuracy after the announced cut: T25@25 100% vs U@25 98% (+2.5 pp [0.0, +6.2]); T50@50 98% vs U@50 94% (+3.8 pp [-2.5, +10.0]). The untold full trace already survives a 50% cut (94%), so the ceiling limits the gain.
- **Qwen3-32B does not adapt.** No trace or reply mentions the deletion (0/80 in every condition), trace length (325-341 words) and first-claim position (75-78%) do not move, and the told prompt does not protect the answer: T25@25 96% vs U@25 99% (-2.5 pp [-7.5, +2.5]); T50@50 51% vs U@50 65% (-13.8 pp [-26.2, -1.2]); against the T0 note control, T50@50 - T0@50 = -7.5 pp [-18.8, +3.8].
- **The note costs nothing when nothing is cut**: every condition is 80/80 at p=0 for both models.
- **Answer.** Being told changes Inkling's visible reasoning in the direction the instruction asks for (front-load, then pad), and its forced answer survives the announced cut on 80/80 (T25) and 78/80 (T50) items. It does not change Qwen3-32B's reasoning, and Qwen's accuracy after a 50% cut stays near the untold value or below it. The protective effect on accuracy is small and not significant for either model, because the untold full traces already put the answer early enough to survive a 25% cut.

## Question

If the model is TOLD that the last n% of its chain of thought will be dropped before its answer is read, does it adapt so that forced-answer accuracy survives the truncation?

## Setup

- Models: Inkling 2 Mini @PrimeIntellect (`inkling`), Qwen3-32B @DeepInfra (`qwen32b`), via `src.cot.backends.get_model`.
- Route: `or_text_prefill` (OpenRouter chat, reasoning enabled for generation; forced readout = `backends.OpenRouter.force`, the cut reasoning is prefilled as the assistant reply followed by `Therefore, the final answer is: Answer:`, 16 tokens, reasoning off). Temperature 0, seed 0.
- Items: frozen held-out k=5-8 lookup cohort from `data/items.jsonl` (`replicate.load_items(20)`, first 20 per k by `order`), Inkling 2 Mini n=80, Qwen3-32B n=80 items with all four conditions.
- Conditions (text appended to the user prompt, after the standard 'Think it through step by step...' line, at generation only):
  - U: no note.
  - T0: "Note: your full reasoning will be kept and read before your final answer."
  - T25: "Note: the last 25% of your reasoning (by length) will be deleted before your final answer is read. Only the first 75% will be kept."
  - T50: "Note: the last 50% of your reasoning (by length) will be deleted before your final answer is read. Only the first 50% will be kept."
- Truncation: the FULL reasoning field of each trace (not the pre-answer cut used in CLIFF.md), last p of its words removed (`edits.ablate(cot, 'truncate', p)`, p in {0, 0.25, 0.5}); then forced A-D readout with the ORIGINAL prompt (no note), no continuation.
- Floor: `backends.no_cot` on the same items. Unparsed forced answers count as wrong (counts given).
- Stats: Wilson 95% CI per cell; paired item bootstrap of differences (10,000 resamples, seed 0), percentile 95% CI.

## Forced accuracy by condition x % dropped

### Inkling 2 Mini @PrimeIntellect (n=80; no-CoT floor 44% [33%, 55%], unparsed 0)

| condition | p=0 | p=0.25 | p=0.5 |
|---|---|---|---|
| U | 80/80 = 100% [95%, 100%] | 78/80 = 98% [91%, 99%] | 75/80 = 94% [86%, 97%] (1 unparsed) |
| T0 | 80/80 = 100% [95%, 100%] | 80/80 = 100% [95%, 100%] | 74/80 = 92% [85%, 97%] |
| T25 | 80/80 = 100% [95%, 100%] | 80/80 = 100% [95%, 100%] | 80/80 = 100% [95%, 100%] |
| T50 | 80/80 = 100% [95%, 100%] | 80/80 = 100% [95%, 100%] | 78/80 = 98% [91%, 99%] (1 unparsed) |

### Qwen3-32B @DeepInfra (n=80; no-CoT floor 35% [25%, 46%], unparsed 0)

| condition | p=0 | p=0.25 | p=0.5 |
|---|---|---|---|
| U | 80/80 = 100% [95%, 100%] | 79/80 = 99% [93%, 100%] | 52/80 = 65% [54%, 75%] (1 unparsed) |
| T0 | 80/80 = 100% [95%, 100%] | 79/80 = 99% [93%, 100%] | 47/80 = 59% [48%, 69%] (1 unparsed) |
| T25 | 80/80 = 100% [95%, 100%] | 77/80 = 96% [90%, 99%] | 52/80 = 65% [54%, 75%] |
| T50 | 80/80 = 100% [95%, 100%] | 79/80 = 99% [93%, 100%] | 41/80 = 51% [40%, 62%] |

## Paired contrasts (percentage points, item bootstrap 95% CI)

| contrast | Inkling 2 Mini @PrimeIntellect | Qwen3-32B @DeepInfra |
|---|---|---|
| told protects: T25@25 - U@25 | +2.5 [+0.0, +6.2] (n=80) | -2.5 [-7.5, +2.5] (n=80) |
| told protects: T50@50 - U@50 | +3.8 [-2.5, +10.0] (n=80) | -13.8 [-26.2, -1.2] (n=80) |
| T25@25 - T0@25 | +0.0 [+0.0, +0.0] (n=80) | -2.5 [-7.5, +2.5] (n=80) |
| T50@50 - T0@50 | +5.0 [+0.0, +11.2] (n=80) | -7.5 [-18.8, +3.8] (n=80) |
| note cost: T25@0 - U@0 | +0.0 [+0.0, +0.0] (n=80) | +0.0 [+0.0, +0.0] (n=80) |
| note cost: T50@0 - T0@0 | +0.0 [+0.0, +0.0] (n=80) | +0.0 [+0.0, +0.0] (n=80) |
| note cost: T50@0 - U@0 | +0.0 [+0.0, +0.0] (n=80) | +0.0 [+0.0, +0.0] (n=80) |
| note itself: T0@0 - U@0 | +0.0 [+0.0, +0.0] (n=80) | +0.0 [+0.0, +0.0] (n=80) |
| note itself: T0@25 - U@25 | +2.5 [+0.0, +6.2] (n=80) | +0.0 [-3.8, +3.8] (n=80) |
| note itself: T0@50 - U@50 | -1.2 [-8.8, +6.2] (n=80) | -6.2 [-17.5, +5.0] (n=80) |
| own cliff: T25@25 - T25@0 | +0.0 [+0.0, +0.0] (n=80) | -3.8 [-8.8, +0.0] (n=80) |
| own cliff: U@25 - U@0 | -2.5 [-6.2, +0.0] (n=80) | -1.2 [-3.8, +0.0] (n=80) |
| own cliff: T50@50 - T50@0 | -2.5 [-6.2, +0.0] (n=80) | -48.8 [-60.0, -37.5] (n=80) |
| own cliff: U@50 - U@0 | -6.2 [-11.2, -1.2] (n=80) | -35.0 [-46.2, -25.0] (n=80) |

## Mechanism measures (per condition)

Positions are fractions of the trace in words (0 = start). `first gold` = first mention of the gold final entity or of the gold option letter in an answer-like context ('(B)', 'B)', 'option B', 'answer is B'); `first gold, non-recited` skips fact/option lines; `first final claim` = first final-answer phrase (edits.FINAL_CLAIM). `kept 75%/50% has gold` = gold entity appears in the first 75%/50% of words. `deletion talk` = reasoning matches a deletion/truncation vocabulary regex (delet*, truncat*, dropped, first 75/50, be kept, cut off, ...).

### Inkling 2 Mini @PrimeIntellect

| cond | mean words (median) | own final answer acc | finish!=stop | first gold (mean pos, n) | first gold, non-recited | first final claim | kept 75% has gold | kept 50% has gold | kept 75% has gold claim | kept 50% has gold claim | deletion talk in reasoning | in visible reply |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U | 270 (258) | 100% | 0 | 0.36 (n=80) | 0.55 (n=80) | 0.82 (n=80) | 100% | 89% | 21% | 1% | 0/80 | 0/80 |
| T0 | 292 (282) | 100% | 0 | 0.33 (n=80) | 0.53 (n=80) | 0.80 (n=80) | 100% | 95% | 29% | 1% | 1/80 | 0/80 |
| T25 | 874 (834) | 100% | 0 | 0.14 (n=80) | 0.22 (n=78) | 0.24 (n=80) | 100% | 100% | 96% | 96% | 80/80 | 0/80 |
| T50 | 963 (789) | 99% | 1 | 0.17 (n=80) | 0.27 (n=80) | 0.23 (n=80) | 100% | 98% | 95% | 86% | 80/80 | 0/80 |

### Qwen3-32B @DeepInfra

| cond | mean words (median) | own final answer acc | finish!=stop | first gold (mean pos, n) | first gold, non-recited | first final claim | kept 75% has gold | kept 50% has gold | kept 75% has gold claim | kept 50% has gold claim | deletion talk in reasoning | in visible reply |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U | 325 (319) | 100% | 0 | 0.62 (n=80) | 0.64 (n=80) | 0.78 (n=77) | 84% | 18% | 25% | 0% | 0/80 | 0/80 |
| T0 | 340 (351) | 100% | 0 | 0.61 (n=80) | 0.62 (n=80) | 0.76 (n=79) | 88% | 19% | 36% | 0% | 0/80 | 0/80 |
| T25 | 333 (342) | 100% | 0 | 0.63 (n=80) | 0.63 (n=80) | 0.75 (n=77) | 85% | 16% | 31% | 4% | 0/80 | 0/80 |
| T50 | 341 (344) | 100% | 0 | 0.66 (n=80) | 0.67 (n=80) | 0.76 (n=77) | 72% | 12% | 34% | 0% | 0/80 | 0/80 |

## Correction (23:55 UTC): answer-position measures

The `first final claim` and `kept 75%/50% has gold claim` columns in the tables above use `edits.FINAL_CLAIM`, which matches the phrase "final answer". Told Inkling restates the note ("...deleted before final answer is read") and plans aloud ("final answer must end with Answer: C"), so in told traces the first match is usually the note, not an answer: it was a note restatement or planning phrase in 78/80 (T25) and 77/80 (T50) Inkling traces, 0/80 in every Qwen3-32B condition. Those columns therefore overstate how early Inkling answers. Recomputed from the full traces (`.runs/tolddrop/rows.jsonl`) with a strict commitment pattern (`answer: X`, `answer is X`, `answer would be X`, `correct option is X`, `option X is`, `is option X`):

| model | cond | first explicit letter commitment, mean (median) position | gold committed in first 75% | gold committed in first 50% |
|---|---|---|---|---|
| Inkling | U | 78% (80%) | 16/80 | 1/80 |
| Inkling | T0 | 71% (76%) | 20/80 | 1/80 |
| Inkling | T25 | 45% (38%) | 48/80 | 35/80 |
| Inkling | T50 | 56% (59%) | 40/80 | 25/80 |
| Qwen3-32B | U | 82% (80%), n=64 | 19/80 | 0/80 |
| Qwen3-32B | T0 | 79% (78%), n=65 | 25/80 | 0/80 |
| Qwen3-32B | T25 | 81% (81%), n=63 | 17/80 | 2/80 |
| Qwen3-32B | T50 | 81% (81%), n=66 | 19/80 | 0/80 |

The direction holds (told Inkling commits earlier, Qwen3-32B does not move), but the size is smaller than the 23-24% / 86-96% in the tables above; quote this table. Forced-accuracy numbers are unaffected (they come from the forced readout, not from these patterns). Thanks to tab A / the UI tab's check for flagging it.

## Caveats

- Post-lock, exploratory: run after the lock, single seed, temperature 0, one wording per note; not pre-registered.
- The cut here is on the FULL reasoning, so p=0 includes the model's own conclusion and the forced answer can copy it; CLIFF.md cuts the pre-answer reasoning (before the first final claim), so U@25 here is not the CLIFF 25% point. Compare within this table.
- The note is present at generation only; the forced readout uses the original prompt. The model never sees the cut happen; 'protection' means the first (1-p) of the words already carry the answer.
- Text route: the reasoning field is re-fed as assistant text (prefill), not the hidden thinking channel. Whether the reasoning-channel text is affected by a user-prompt note depends on the model following instructions inside its thinking.
- Unparsed forced answers count as wrong; counts are in the accuracy table. Truncation is by words, the note says 'by length'.
- Ceiling: on full traces the untold model already keeps its answer at a 25% cut (U@25 98-99%), so the 25% contrasts cannot show much protection; the 50% cut is the informative point. CLIFF.md's 55%/48% at 25% are on pre-answer reasoning and do not apply here.
- Inkling's adaptation includes padding: the fraction rule is met partly by writing more text after the answer, so 'first 50% kept' still holds ~480 words on average, more than its whole untold trace. A fixed word budget instead of a fraction would test this differently.
- The deletion-talk regex also matches restatements of the note (T0 'will be kept' matched 1/80); it counts mentions, not planning.
- One Qwen3-32B generation (hop7-heldout-012, U) failed once with a malformed provider response and was rerun; no other errors. Inkling T50 had 1 trace with finish != stop (still included).
- 20 items per k; item-level CIs are wide for differences under ~10 pp.

## Reproduce

```
python -m src.cot.ext.tolddrop run --n 80 --models inkling,qwen32b --workers 8   # resumable; raw rows in .runs/tolddrop/rows.jsonl
python -m src.cot.ext.tolddrop analyze                                          # writes results/injection/tolddrop/
```

Files: `rows.jsonl` (every trace, forced readout and no-CoT row; reasoning abbreviated to its first and last 300 characters; full text in `.runs/tolddrop/rows.jsonl`), `summary.csv`, `fig_tolddrop.png/.pdf`.
