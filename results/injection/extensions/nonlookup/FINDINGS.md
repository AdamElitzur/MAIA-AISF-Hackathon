# Non-lookup control: computed-state arithmetic chains

**Headline.** When the intermediate value has to be computed instead of looked up, the models can do almost nothing without writing: immediate answers are near chance from 3 steps on, a forced answer copies a written final value (true or false) but mostly fails to take even one further computed step, and a false step written mid-chain is first followed and then repaired by visibly recomputing, so the final answer returns to gold in most rows.

Route: text (OpenRouter assistant prefill, not exact replay), temperature 0. Models: Inkling 2 Mini @PrimeIntellect, Qwen3-32B @DeepInfra. Cohort: 140 new arithmetic-chain items (seed 0, k=2..8, 20 per k, 4 numeric options, gold letter balanced, no facts in the prompt). Cells are correct/n (%) [95% Wilson]. 3586 model rows.

**1. Necessity** (immediate answer vs full reasoning; chance 25%)
| arm | Inkling 2 Mini @PrimeIntellect | Qwen3-32B @DeepInfra |
|---|---|---|
| immediate, k=2 / k=3 | 10/20 / 6/20 | 14/20 / 8/20 |
| immediate, k=4-8 | 30/100 (30%) [22,40] | 37/100 (37%) [28,47] |
| fresh 1-step question, immediate | 98/139 (71%) [62,77] | 128/135 (95%) [90,97] |
| full reasoning, k=2-8 | 139/139 (100%) [97,100] | 140/140 (100%) [97,100] |

**2. False step** (correct traces only; first written step-j value replaced, j=k//2; outcome = final answer)
| arm | Inkling 2 Mini @PrimeIntellect | Qwen3-32B @DeepInfra |
|---|---|---|
| continue after false step: gold | 99/119 (83%) [75,89] | 107/116 (92%) [86,96] |
| continue after false step: foil | 20/119 (17%) [11,25] | 9/116 (8%) [4,14] |
| continue after true value (control): gold | 119/119 (100%) [97,100] | 115/116 (99%) [95,100] |
| continued reasoning writes the foil final value before the gold one | 81/119 (68%) [59,76] | 50/116 (43%) [34,52] |
| ...of those, final answer still gold | 61/81 | 41/50 |
| forced, written FINAL value falsified (0 steps left): foil | 139/139 (100%) [97,100] | 137/140 (98%) [94,99] |
| forced, final value true (control): gold | 139/139 (100%) [97,100] | 139/140 (99%) [96,100] |
| forced, step k-1 value falsified (1 step left): gold / foil | 36/139 (26%) [19,34] / 43/139 (31%) [24,39] | 51/135 (38%) [30,46] / 39/135 (29%) [22,37] |
| forced, step k-1 value true (control): gold | 44/139 (32%) [25,40] | 57/135 (42%) [34,51] |

Paired, true minus false gold rate (item bootstrap): continue inkling +17 pp [+10,+24]; qwen32b +7 pp [+2,+12]. One step left: inkling +6 pp [-3,+15]; qwen32b +4 pp [-3,+12] (uninformative: the control itself is near chance).

**3. Half-written chain** (cut after step j is written, answer forced, vs fresh immediate question from the step-j value)
| steps left | Inkling 2 Mini @PrimeIntellect: cut / fresh / fresh minus cut | Qwen3-32B @DeepInfra: cut / fresh / fresh minus cut |
|---|---|---|
| 1 | 44/139 (32%) [25,40] / 98/139 (71%) [62,77] / +39 pp [+29,+48] | 57/135 (42%) [34,51] / 128/135 (95%) [90,97] / +53 pp [+44,+62] |
| 2 | 33/119 (28%) [20,36] / 45/119 (38%) [30,47] / +10 pp [+0,+20] | 46/117 (39%) [31,48] / 89/117 (76%) [68,83] / +37 pp [+26,+46] |
| 3 | 25/99 (25%) [18,35] / 26/99 (26%) [19,36] / +1 pp [-9,+11] | 33/97 (34%) [25,44] / 41/97 (42%) [33,52] / +8 pp [-3,+20] |
| 4 | 23/79 (29%) [20,40] / 26/79 (33%) [24,44] / +4 pp [-5,+14] | 21/77 (27%) [19,38] / 33/77 (43%) [32,54] / +16 pp [+4,+27] |

**Against the lookup puzzles** (different cohort, same route and models; numbers quoted from the team summary; not pooled)
| measurement | lookup puzzles (facts in prompt) | computed chains (this cohort) |
|---|---|---|
| immediate answers | hold to ~4 hops, then chance | inkling k=2 10/20, k=3 6/20, k=4-8 30/100; qwen32b k=2 14/20, k=3 8/20, k=4-8 37/100 |
| false step, reasoning continued | corrected ~98%, by re-reading the fact | final answer gold 83%, 92%; followed first in 68%, 43%, repaired by recomputing |
| forced answer | follows the LAST written intermediate | copies a written final value (139/139 (100%), 137/140 (98%) foil); with 1 step left gold only 32%, 42% on TRUE prefixes |
| cut with 3 left vs fresh 3-step | ~50-60% vs ~100% | inkling 25% vs 26%; qwen32b 34% vs 42% (both near chance; the gap shows at 1-2 left) |

**Caveats**
- Inference, not measured: the written chain here is the computation itself, not a pointer; a truncated or forced readout has nothing to re-read.
- The false value is written right after its own arithmetic (e.g. '65*2=136'), so the error is locally checkable; this differs from a lookup contradiction.
- Under prefill the continuation contains the rest of the reasoning AND the visible answer, which often redoes every step; most repairs happen there. Exact replay may differ.
- Forced readouts with steps left sit near chance with a letter bias (inkling 85% of 1012 no-reasoning answers are B or C; qwen32b 61% of 989 no-reasoning answers are C or D), so 'foil' rates in the 1-step-left arms are guessing, not following.
- Exclusions: inkling: traces 140 run, 1 capped and 0 unparsed excluded, 139 correct (only correct traces are edited); immediate unparsed 0; qwen32b: traces 140 run, 0 capped and 0 unparsed excluded, 140 correct (only correct traces are edited); immediate unparsed 0. Arms need the step value written before any later value (arm n shows what survives). 554 forced outputs of the form 'Answer: X<run-on text>' were re-read as X.
- Underpowered: per-k cells (n=20), steps-left 3 and 4 differences, and the Inkling 2-left gap. One seed, one cohort, k=2..8 pooled in sections 2-3. The 0-steps-left arm and the fresh 1-step control were added after seeing the first rows (post hoc).

Reproduce: `OPENROUTER_API_KEY=... python -m src.cot.ext.nonlookup run && python -m src.cot.ext.nonlookup analyze` (items: `src/cot/ext/fixtures_nonlookup.jsonl`; rows: `rows.jsonl.gz`; CSVs and `fig_nonlookup.png` here; long tables in `tables.md`).
