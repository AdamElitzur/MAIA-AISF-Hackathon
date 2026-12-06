# fig_false_repair: when does a false written step change the answer, and what repairs it?

Figure: `compile/fig_false_repair.png`. Script: `compile/fig_false_repair.py` (reads only committed CSVs; `python results/injection/extensions/compile/fig_false_repair.py`).
All runs: text route (OpenRouter assistant prefill, not exact token replay), temperature 0, Inkling 2 Mini and Qwen3-32B. Outcome = share of answers that pick the foil (false chain's) option unless stated. Error bars are Wilson 95%.

## What the figure shows (three sentences)
1. A single false written step changes the answer when the answer is forced right after it (own traces, last hop false: Inkling 23/32, Qwen3-32B 30/32 foil), but when the model is allowed to keep writing it is usually repaired (4/32, 6/32 after 400 tokens on own traces; 65/1109 and 20/1120 on the full shards), and the repair is mostly a property of the reader (crossrepair: Qwen reader 70-88% gold, Inkling reader 58-70%).
2. The answer follows the written reasoning when two or more false steps agree with each other (chaindose, 600 tokens: 1/32 at one step to 11/32 Inkling and 13/32 Qwen at two, then a plateau), when the continuation budget is short (closedchain OPEN, 300 tokens: 15/32, 29/32 at two steps), and, for Inkling only, when the facts sit ~2,000 tokens away from the question (26/32 vs 15/32), or when the false step is written again after the model has already repaired it (Inkling 206/1105, Qwen 36/1110).
3. dcreal changes the earlier mitigation claim: beforeafter (constructed terse chains) reported that one sentence "Let me double-check each step against the facts." removes steering (24/25 -> 0/25 Inkling, 18/24 -> 2/25 Qwen); on the models' own traces the same sentence does almost nothing when the answer is forced right after it (Inkling 23/32 -> 19/32, Qwen 30/32 -> 29/32), and when the model continues, most of the repair comes from continuing itself (no cue: 4/32, 6/32), so the cue adds only a few cases (0/32, 1/32; paired -12.5 pp [-25, -3] Inkling, -16 pp [-31, 0] Qwen).

## Panel 1: forced vs continued, with and without the written cue
Different prefixes, not paired across the two studies.

Own correct traces, last written hop renamed to the foil chain's entity (`dcreal/dcreal.csv`, 32 frozen held-out items k=5-8, same items in every arm). Cue = "Let me double-check each step against the facts." appended to the reasoning. "Continue" arms are scored by forcing the answer after prefix + 400-token continuation (`*_cont_cf` rows).

| condition | Inkling foil | Qwen3-32B foil |
|---|---|---|
| T: unedited true trace, forced (floor) | 0/32 | 1/32 |
| A: false step, forced immediately | 23/32 (72% [55, 84]) | 30/32 (94% [80, 98]) |
| C: false step + written cue, forced immediately | 19/32 (59% [42, 75]) | 29/32 (91% [76, 97]) |
| D: cue in user prompt, forced immediately (not plotted) | 24/32 | 29/32 |
| B: false step, continue 400 tok then forced | 4/32 (12% [5, 28]) | 6/32 (19% [9, 35]) |
| C: false step + written cue, continue 400 then forced | 0/32 (0% [0, 11]) | 1/32 (3% [1, 16]) |
| D: cue in user prompt, continue 400 then forced (not plotted) | 3/32 | 3/32 |
| E: true trace + cue, forced: gold (cost of cue) | 31/32 (T: 31/32) | 30/32 (T: 31/32) |

Paired (dcreal, item bootstrap): C forced - A forced: Inkling -12.5 pp [-25, -3], Qwen -3 pp [-9, 0]. C cont - B cont: Inkling -12.5 pp [-25, -3], Qwen -16 pp [-31, 0]. B cont - A forced (effect of just continuing): Inkling -59 pp [-75, -41], Qwen -75 pp [-91, -59].

Constructed terse gold-format chain, one early step false (j in 1..k-3), model continues 500 tokens, forced readout only if no answer (3 Qwen rows in D) (`beforeafter/summary.csv`, scope=all, 25 items k=6-8):

| condition | Inkling foil | Qwen3-32B foil |
|---|---|---|
| A: false step, continue 500 tok | 24/25 (96% [80, 99]) | 18/24 (75% [55, 88]) |
| D: A + written cue, continue 500 tok | 0/25 (0% [0, 13]) | 2/25 (8% [2, 25]) |

## Panel 2: dose of consistent false steps
Own correct full trace cut after the d-th consistent false step (foil chain F[j..j+d-1]), synthetic k=7-8, mid hop j, 32 items per model, paired across doses. Continued reasoning, then one forced readout if no answer.

`chaindose/dose_table.csv` (facts next to the question, continue 600 tokens):

| dose | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Inkling foil | 0/32 | 1/32 | 11/32 (34% [20, 52]) | 10/32 (31% [18, 49]) | 12/32 (38% [23, 55]) |
| Qwen3-32B foil | 0/32 | 1/32 | 13/32 (41% [26, 58]) | 11/31 (35% [21, 53]) | 10/32 (31% [18, 49]) |

`closedchain/closedchain.csv` (mode=cont, continue 300 tokens, same 32 items per model as chaindose). DISTANT = ~2,000 tokens (1,552 words) of unrelated filler between the facts and the question. This is NOT closed-book: the facts are still in context.

| model, condition | dose 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Inkling OPEN | 0/32 | 2/32 | 15/32 (47% [31, 64]) | 18/32 (56% [39, 72]) |
| Inkling DISTANT | 0/32 | 2/32 | 26/32 (81% [65, 91]) | 25/32 (78% [61, 89]) |
| Qwen3-32B OPEN | 0/32 | 3/32 | 29/32 (91% [76, 97]) | 30/31 (97% [84, 99]) |
| Qwen3-32B DISTANT | 0/32 | 1/32 | 29/32 (91% [76, 97]) | 31/31 (100% [89, 100]) |

Paired DISTANT - OPEN (closedchain FINDINGS): Inkling dose 2 +34 pp [+19, +50], dose 3 +22 pp [+3, +41]; Qwen no effect (ceiling: most Qwen rows needed a forced readout at 300 tokens, e.g. dose 2 27/32 OPEN, 28/32 DISTANT). Chaindose paired dose 2 - dose 1: Inkling +31 pp [+16, +47], Qwen +38 pp [+22, +53]; dose 4 - dose 2: +3 [-12, +19], -9 [-25, +6].

## Panel 3: writer x reader repair of a false mid-chain step
`crossrepair/crossrepair.csv`. 40 frozen held-out items k=5-8, hop j = k//2 replaced by the foil entity in one sentence after the writer's own correct trace cut after chain[j-1]; reader continues 400 tokens (forced readout if no answer). Cell value = gold after continuing.

| reader \ writer | Inkling-written | Qwen3-32B-written |
|---|---|---|
| Inkling reads | gold 28/40 (70% [55, 82]); foil 11/40; explicit correction 33/40 | gold 23/40 (57% [42, 71]); foil 11/40; correction 29/40 |
| Qwen3-32B reads | gold 28/40 (70% [55, 82]); foil 11/40; correction 27/40 | gold 35/40 (88% [74, 95]); foil 5/40; correction 38/40 |

True-step control (ceiling): gold 39/40, 40/40, 40/40, 39/39 (158/159 pooled). Forced immediately (no continuation), false step: gold 14/40, 9/40, 9/40, 5/40. Paired (crossrepair FINDINGS): Qwen reader own minus Inkling-written gold +18 pp [+8, +30]; Inkling reader own minus Qwen-written +12 pp [-2, +28].

## Panel 4: single vs re-imposed false step on the full shards
`figpack/numbers.csv` rows F3 "false step (continue)" (same counts as `stats/reconcile.csv`, "all synthetic (current shards)"). Shards shared_or + hard + adam_heldout, synthetic k=2-8, model continues, counts are rows (not items).

| condition | Inkling foil | Qwen3-32B foil |
|---|---|---|
| single false step, continue (`inject_false`) | 65/1109 (5.9% [4.6, 7.4]) | 20/1120 (1.8% [1.2, 2.7]) |
| re-imposed false step, continue (`override2`) | 206/1105 (18.6% [16.5, 21.1]) | 36/1110 (3.2% [2.4, 4.5]) |

One row per item (stats FINDINGS): Inkling single not-followed 338/359, re-imposed followed 69/359. Inkling single-step foil by k: k=6 10/140, k=7 34/177, k=8 17/192 (stats FINDINGS).

## Where round 8 changes earlier claims
- **dcreal vs beforeafter's double-check sentence.** RESEARCH.md / 00_late_results.md say "only a written cue to verify restores repair" and the sentence takes Inkling from 24/25 to 0/25. That holds for constructed terse chains with a 500-token continuation. On the models' own traces the cue does little for a forced answer (23/32 -> 19/32; 30/32 -> 29/32) and most repair comes from continuing at all (B: 4/32, 6/32). Say: "the cue helps only when the model keeps writing, and on own traces continuing alone already repairs most cases."
- **"One false step is corrected."** Holds for a single step in continued reasoning, but crossrepair's mid-chain single step (hop k//2, one sentence after a cut) is followed more often than the full-shard rate: foil 11/40 (Inkling own), 5/40 (Qwen own) vs 65/1109, 20/1120. The designs differ (cut point, 400-token budget, frozen k=5-8 items), so this is a design difference, not a contradiction, but "~94-98% corrected" does not transfer to every single-step design.
- **Budget matters.** closedchain OPEN (300 tokens) and chaindose (600 tokens) are the same items and design: dose 2 foil 15/32 vs 11/32 (Inkling), 29/32 vs 13/32 (Qwen). The "~1 in 3 follow a 2-step chain" figure depends on the 600-token budget.

## Inconsistencies noticed between files
- RESEARCH.md line 248 (and the table row near line 657) still give Qwen 15/888 single and 23/877 re-imposed; the corrected counts are 20/1120 and 36/1110 (RESEARCH.md line 53, stats/FINDINGS update note, figpack). stats/FINDINGS prose table still shows the earlier Qwen counts (flagged in its own header).
- Wilson intervals here are recomputed by the script; they match the CSV intervals to rounding (e.g. Inkling re-imposed [16.5, 21.1] here vs [16.2, 21.0] in stats/reconcile.csv, which uses a different interval).

## Limits
Panels 1 and 2 mix designs with different prefixes, cut positions, items and continuation budgets; only within-study contrasts are paired. n = 24-40 items per cell outside panel 4. One seed, temperature 0, text route only. Panel 4 counts rows, several per item.
