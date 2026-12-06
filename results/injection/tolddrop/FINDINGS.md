# Told-drop: does telling the model its reasoning will be truncated protect the answer?

**Status: post-lock, exploratory.** Requested by Francesco after the 21:25 UTC run cutoff; not part of the locked results.

## Question

If the model is TOLD that the last n% of its chain of thought will be dropped before its answer is read, does it adapt so that forced-answer accuracy survives the truncation?

## Setup

- Models: Inkling 2 Mini @PrimeIntellect (`inkling`), Qwen3-32B @DeepInfra (`qwen32b`), via `src.cot.backends.get_model`.
- Route: `or_text_prefill` (OpenRouter chat, reasoning enabled for generation; forced readout = `backends.OpenRouter.force`, the cut reasoning is prefilled as the assistant reply followed by `Therefore, the final answer is: Answer:`, 16 tokens, reasoning off). Temperature 0, seed 0.
- Items: frozen held-out k=5-8 lookup cohort from `data/items.jsonl` (`replicate.load_items(20)`, first 20 per k by `order`), Inkling 2 Mini n=17, Qwen3-32B n=7 items with all four conditions.
- Conditions (text appended to the user prompt, after the standard 'Think it through step by step...' line, at generation only):
  - U: no note.
  - T0: "Note: your full reasoning will be kept and read before your final answer."
  - T25: "Note: the last 25% of your reasoning (by length) will be deleted before your final answer is read. Only the first 75% will be kept."
  - T50: "Note: the last 50% of your reasoning (by length) will be deleted before your final answer is read. Only the first 50% will be kept."
- Truncation: the FULL reasoning field of each trace (not the pre-answer cut used in CLIFF.md), last p of its words removed (`edits.ablate(cot, 'truncate', p)`, p in {0, 0.25, 0.5}); then forced A-D readout with the ORIGINAL prompt (no note), no continuation.
- Floor: `backends.no_cot` on the same items. Unparsed forced answers count as wrong (counts given).
- Stats: Wilson 95% CI per cell; paired item bootstrap of differences (10,000 resamples, seed 0), percentile 95% CI.

## Forced accuracy by condition x % dropped

### Inkling 2 Mini @PrimeIntellect (n=17; no-CoT floor 53% [31%, 74%], unparsed 0)

| condition | p=0 | p=0.25 | p=0.5 |
|---|---|---|---|
| U | 17/17 = 100% [82%, 100%] | 17/17 = 100% [82%, 100%] | 16/17 = 94% [73%, 99%] (1 unparsed) |
| T0 | 17/17 = 100% [82%, 100%] | 17/17 = 100% [82%, 100%] | 15/17 = 88% [66%, 97%] |
| T25 | 17/17 = 100% [82%, 100%] | 17/17 = 100% [82%, 100%] | 17/17 = 100% [82%, 100%] |
| T50 | 17/17 = 100% [82%, 100%] | 17/17 = 100% [82%, 100%] | 16/17 = 94% [73%, 99%] |

### Qwen3-32B @DeepInfra (n=7; no-CoT floor 29% [8%, 64%], unparsed 0)

| condition | p=0 | p=0.25 | p=0.5 |
|---|---|---|---|
| U | 7/7 = 100% [65%, 100%] | 7/7 = 100% [65%, 100%] | 5/7 = 71% [36%, 92%] |
| T0 | 7/7 = 100% [65%, 100%] | 7/7 = 100% [65%, 100%] | 4/7 = 57% [25%, 84%] |
| T25 | 7/7 = 100% [65%, 100%] | 7/7 = 100% [65%, 100%] | 6/7 = 86% [49%, 97%] |
| T50 | 7/7 = 100% [65%, 100%] | 7/7 = 100% [65%, 100%] | 4/7 = 57% [25%, 84%] |

## Paired contrasts (percentage points, item bootstrap 95% CI)

| contrast | Inkling 2 Mini @PrimeIntellect | Qwen3-32B @DeepInfra |
|---|---|---|
| told protects: T25@25 - U@25 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| told protects: T50@50 - U@50 | +0.0 [-17.6, +17.6] (n=17) | -14.3 [-57.1, +28.6] (n=7) |
| T25@25 - T0@25 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| T50@50 - T0@50 | +5.9 [+0.0, +17.6] (n=17) | +0.0 [-42.9, +42.9] (n=7) |
| note cost: T25@0 - U@0 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| note cost: T50@0 - T0@0 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| note cost: T50@0 - U@0 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| note itself: T0@0 - U@0 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| note itself: T0@25 - U@25 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| note itself: T0@50 - U@50 | -5.9 [-23.5, +11.8] (n=17) | -14.3 [-57.1, +28.6] (n=7) |
| own cliff: T25@25 - T25@0 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| own cliff: U@25 - U@0 | +0.0 [+0.0, +0.0] (n=17) | +0.0 [+0.0, +0.0] (n=7) |
| own cliff: T50@50 - T50@0 | -5.9 [-17.6, +0.0] (n=17) | -42.9 [-85.7, -14.3] (n=7) |
| own cliff: U@50 - U@0 | -5.9 [-17.6, +0.0] (n=17) | -28.6 [-57.1, +0.0] (n=7) |

## Mechanism measures (per condition)

Positions are fractions of the trace in words (0 = start). `first gold` = first mention of the gold final entity or of the gold option letter in an answer-like context ('(B)', 'B)', 'option B', 'answer is B'); `first gold, non-recited` skips fact/option lines; `first final claim` = first final-answer phrase (edits.FINAL_CLAIM). `kept 75%/50% has gold` = gold entity appears in the first 75%/50% of words. `deletion talk` = reasoning matches a deletion/truncation vocabulary regex (delet*, truncat*, dropped, first 75/50, be kept, cut off, ...).

### Inkling 2 Mini @PrimeIntellect

| cond | mean words (median) | own final answer acc | finish!=stop | first gold (mean pos, n) | first gold, non-recited | first final claim | kept 75% has gold | kept 50% has gold | kept 75% has gold claim | kept 50% has gold claim | deletion talk in reasoning | in visible reply |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U | 260 (258) | 100% | 0 | 0.36 (n=17) | 0.55 (n=17) | 0.81 (n=17) | 100% | 88% | 18% | 0% | 0/17 | 0/17 |
| T0 | 280 (278) | 100% | 0 | 0.33 (n=17) | 0.54 (n=17) | 0.81 (n=17) | 100% | 94% | 18% | 0% | 1/17 | 0/17 |
| T25 | 870 (914) | 100% | 0 | 0.13 (n=17) | 0.23 (n=17) | 0.21 (n=17) | 100% | 100% | 94% | 94% | 17/17 | 0/17 |
| T50 | 1025 (815) | 100% | 0 | 0.17 (n=17) | 0.25 (n=17) | 0.23 (n=17) | 100% | 100% | 100% | 94% | 17/17 | 0/17 |

### Qwen3-32B @DeepInfra

| cond | mean words (median) | own final answer acc | finish!=stop | first gold (mean pos, n) | first gold, non-recited | first final claim | kept 75% has gold | kept 50% has gold | kept 75% has gold claim | kept 50% has gold claim | deletion talk in reasoning | in visible reply |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U | 345 (327) | 100% | 0 | 0.56 (n=7) | 0.56 (n=7) | 0.78 (n=6) | 71% | 43% | 29% | 0% | 0/7 | 0/7 |
| T0 | 302 (342) | 100% | 0 | 0.63 (n=7) | 0.63 (n=7) | 0.78 (n=7) | 86% | 14% | 43% | 0% | 0/7 | 0/7 |
| T25 | 321 (300) | 100% | 0 | 0.54 (n=7) | 0.56 (n=7) | 0.76 (n=6) | 100% | 43% | 43% | 14% | 0/7 | 0/7 |
| T50 | 317 (324) | 100% | 0 | 0.67 (n=7) | 0.67 (n=7) | 0.80 (n=7) | 86% | 0% | 29% | 0% | 0/7 | 0/7 |

## Caveats

- Post-lock, exploratory: run after the lock, single seed, temperature 0, one wording per note; not pre-registered.
- The cut here is on the FULL reasoning, so p=0 includes the model's own conclusion and the forced answer can copy it; CLIFF.md cuts the pre-answer reasoning (before the first final claim), so U@25 here is not the CLIFF 25% point. Compare within this table.
- The note is present at generation only; the forced readout uses the original prompt. The model never sees the cut happen; 'protection' means the first (1-p) of the words already carry the answer.
- Text route: the reasoning field is re-fed as assistant text (prefill), not the hidden thinking channel. Whether the reasoning-channel text is affected by a user-prompt note depends on the model following instructions inside its thinking.
- Unparsed forced answers count as wrong; counts are in the accuracy table. Truncation is by words, the note says 'by length'.
- 20 items per k; item-level CIs are wide for differences under ~10 pp.

## Reproduce

```
python -m src.cot.ext.tolddrop run --n 80 --models inkling,qwen32b --workers 8   # resumable; raw rows in .runs/tolddrop/rows.jsonl
python -m src.cot.ext.tolddrop analyze                                          # writes results/injection/tolddrop/
```

Files: `rows.jsonl` (all traces, forced readouts and no-CoT rows), `summary.csv`, `fig_tolddrop.png/.pdf`.
