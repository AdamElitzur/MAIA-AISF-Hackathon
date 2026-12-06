# Second non-lookup family: ball-swap state tracking (STATETRACK)

**Headline.** On a second computed-state task (who holds the red ball after k swaps), immediate answers are at chance from 2 swaps, a forced answer reads the holder from the LAST WRITTEN state and ignores unwritten swaps (so a half-written trace scores below a fresh question by +25 to +37 pp), and a false intermediate state is either caught at once (Inkling 82%) or followed to a first written answer and then repaired by re-deriving (Qwen: first answer foil 94/100, final gold 90/100).

Route: text (OpenRouter assistant prefill, not exact replay), temperature 0. Models: Inkling 2 Mini @PrimeIntellect, Qwen3-32B @DeepInfra. Cohort: 140 new items (`items.jsonl`, seed 0, k=2..8 x 20, options = the 4 people, gold letter balanced 5/5/5/5 per k, solver-checked; foil = answer if middle swap j=k//2 were skipped, always != gold). 1,558 calls (budget 1,600), 0 API errors. Edits in (b),(c) are CONSTRUCTED full-state traces ("After swap i (X and Y): Alice has ..."), not the model's own trace. Cells: correct/n (%) [95% Wilson]; differences: item-clustered bootstrap, 4,000 draws.

**(a) Necessity** (all 140 items; chance 25%; 0 capped, 0 unparsed traces or immediates)
| arm | Inkling | Qwen3-32B |
|---|---|---|
| immediate k=2 / k=3 | 7/20 / 10/20 | 5/20 / 6/20 |
| immediate k=4-8 | 25/100 (25%) [18,34] | 26/100 (26%) [18,35] |
| full reasoning k=4-8 | 98/100 (98%) [93,99] | 100/100 (100%) [96,100] |

**(b) False state after swap j written (state left unchanged as if swap j were skipped), reasoning continued, k=4-8, n=100 per model**
| outcome | Inkling | Qwen3-32B |
|---|---|---|
| first 'Answer:' written = foil | 18/100 (18%) [12,27] | 94/100 (94%) [88,97] |
| final answer gold / foil / other | 82 / 18 / 0 | 90 / 7 / 3 |
| recompute cue ("Wait", re-derives swap j, restarts) before first answer | 82/100 (82%) [73,88]; all 82 gold | 1/100 (1%) [0,5] |
Qwen continues the template from the false state, writes the foil answer, then (still in the text channel) re-derives from the start and ends on gold: its correction is post-hoc recomputation, not a re-read. Inkling either flags the unchanged line immediately (82/82 then gold) or follows it to the foil (18/18).

**(c) Constructed TRUE trace cut with r swaps left, answer forced, vs fresh immediate question from the written state with the r remaining swaps (k in {4,6,8}, 19 items each, n=57 per cell)**
| r | Inkling cut / fresh / fresh-cut pp | Qwen cut / fresh / fresh-cut pp |
|---|---|---|
| 0 | 56/57 (98%) [91,100] / - | 43/57 (75%) [63,85] / - |
| 1 | 22/57 (39%) [27,52] / 40/57 (70%) [57,80] / +32 [+16,+47] | 23/57 (40%) [29,53] / 44/57 (77%) [65,86] / +37 [+25,+49] |
| 2 | 8/57 (14%) [7,25] / 22/57 (39%) [27,52] / +25 [+12,+37] | 9/57 (16%) [9,27] / 26/57 (46%) [33,58] / +30 [+16,+44] |
| 3 | 8/57 (14%) [7,25] / 14/57 (25%) [15,37] / +11 [-2,+23] | 10/57 (18%) [10,29] / 18/57 (32%) [21,44] / +14 [+0,+28] |
Forced answer = red holder in the last written line (items where that is not gold): Inkling 30/31, 44/49, 44/50 (r=1,2,3); Qwen 18/31, 34/49, 30/50. Cut accuracy is BELOW chance for r>=2 because of this. Qwen's forced readout is imperfect even with the final state written (75%; letter/person mapping errors; 3 'X) Name' mismatches scored by name).

**Side by side** (separate cohorts, never pooled; lookup from team brief/`capacity/`, arithmetic from `nonlookup/FINDINGS.md`)
| measurement | lookup puzzles | arithmetic chains | ball swaps (this) |
|---|---|---|---|
| immediate still above chance up to | ~4-5 hops (k50 5.40 Ink, 4.35 Qwen); k=6-8 26/90, 27/90 | ~1-2 steps; k=4-8 30%, 37% | ~0-1 swaps; k=2 35%, 25%; k=4-8 25%, 26% |
| full reasoning | ~100% | 100%, 100% | 98%, 100% |
| false step, continue: final foil | ~2% (re-reads fact) | 17%, 8% | 18%, 7% |
| ... model first commits to foil | not measured | foil value written first 68%, 43% | first answer foil 18%, 94% |
| cut, 1 left: cut vs fresh | (3 left) 54-64% vs 97-100% Ink; 43-49% vs 77-81% Qwen | 32% vs 71% Ink; 42% vs 95% Qwen | 39% vs 70% Ink; 40% vs 77% Qwen |
| forced answer follows last written intermediate | yes | yes (final value 100%, 98%) | yes (88-97% Ink, 58-69% Qwen) |

**Bearing on core questions.** Q1 (supports, sharpens): the hop count at which writing becomes necessary depends on whether intermediates are stated; with computed state it is 1-2 steps on two different task families, not ~4-5. Q3 (qualifies): final-answer robustness to a false step holds (82-90% gold), but on computed tasks it comes from re-deriving, and Qwen's first committed answer follows the false state 94% of the time; a forced readout follows the last written state on all three families.

**Caveats.** (b),(c) use constructed fixed-format traces, not model traces; the false line is locally detectable (state unchanged under a named swap), likely easier to catch than a plausible wrong swap. No true-state continuation control in (b) (budget); r=0 cut is the readout ceiling. Cut/fresh n=57 per cell from 57 items (k=4,6,8 only). Recompute cue is a regex (wait/actually/recheck/restart), spot-checked on 6 rows only. Inference: Qwen's post-answer re-derivation is a text-route artifact of prefill continuing past 'Answer:'.

Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.statetrack items && python -m src.cot.ext.statetrack run --threads 8 && python -m src.cot.ext.statetrack analyze` (rows also in `rows.jsonl.gz`).
