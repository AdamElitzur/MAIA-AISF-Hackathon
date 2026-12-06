# Presentation prep · How much reasoning must a model write down?

This file is the **backup figure index** for the talk: eight slides' worth of claims, figures and the exact numbers to quote. The talk itself is the five-slide sequence in the [4:00 Lead checkpoint](PRESENTATION_CHECKPOINT.md). If you only have two minutes, read [HUMANS.md](HUMANS.md) instead.

## Deadlines (EST)

| When | What |
| --- | --- |
| **5:00–5:30 p.m.** | Build and lock the figure-first deck |
| **6:00 p.m.** | Submit the slides, the repository link and a short reflection |

## Which document to use

| You need | Open |
| --- | --- |
| The five slides we are presenting | [PRESENTATION_CHECKPOINT.md](PRESENTATION_CHECKPOINT.md) |
| Appendix and backup slides | This file |
| Every figure and number, from all lanes | [Shared results page](../results/SHARED_RESULTS.md) |

## The two routes: never mix them

Every number comes from one of two ways of running a model. Label the route on every figure, and never combine both routes into one rate.

| Route | What it means | Used for |
| --- | --- | --- |
| **Exact replay** | We run the model ourselves and replay its exact tokens. | Qwen3-1.7B; Inkling with a set number of internal passes |
| **Text-prefill** | A hosted model (through OpenRouter) is handed the reasoning as text and continues from it. It sees the same text, not the same tokens. | Qwen3-32B, Qwen3-14B, Inkling 2 Mini |

## Words used below

- **Hop:** one lookup step. A 5-hop puzzle needs five lookups in a row.
- **Gold and foil:** the correct answer and a plausible wrong answer, each with its own path through the puzzle's facts.
- **Trace:** the reasoning the model writes before it answers (also called chain of thought or CoT).
- **Forced readout:** we cut the trace and make the model pick one of four answer options straight away. In a **continuation** the model keeps reasoning first.
- **Pass:** one run of Inkling's internal loop. Inkling was post-trained at 3 passes, so 1 and 5 are outside its usual setting.
- **Clean rows:** what is left after dropping rows whose cut trace already reveals the answer (the answer-leak filter).
- **Parse failure:** an output we cannot read as one of the answer options. These are excluded from the counts.
- **pp:** percentage points.

## Backup slides, one by one

Drop a slide rather than squeeze its caveats or merge two routes into one rate.

### 1 · The task

**Claim:** A multi-hop lookup puzzle has a gold path and a plausible foil path.

- **Show:** Adam's [playground screenshot](../results/corruption/playground/playground_false_step.png), or draw the entities as nodes and the facts as edges, with the gold and foil paths highlighted.
- **Label:** the task is synthetic.

### 2 · Last-step locality

**Claim:** A forced answer follows a false **last** step more often than a false earlier step, and more often than it picks the foil when the step is left true.

- **Show:** [fig1_last_step.png](../results/injection/headline/fig1_last_step.png), plus the clean-row rates from [HEADLINE_LEAKCHECK.md](../results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md).
- **Label:** OpenRouter text-prefill, the models, valid n and the parse exclusions.
- **Optional:** exact Qwen 12/22 vs 0/22 as a separate inset, only if the route labels fit.

### 3 · Necessity and position

**Claim:** Empty reasoning hurts. Deleting words at random does less damage than removing the end of the trace.

- **Show:** two figures side by side.
  - Exact Qwen3-1.7B: [paired.png](../results/ablation/qwen17-frozen-heldout-k1-k5/paired.png) (29/30 with the full trace vs 15/30 with an empty one).
  - Text-prefill: [fig2_ablation.png](../results/injection/headline/fig2_ablation.png) (cutting the last 50% vs deleting 50% at random).
- **Label:** the two cohorts and the two routes, separately.

### 4 · The trace as a running record

**Claim:** A half-finished chain can do worse than asking the remaining question fresh. Restating where the chain stands can recover much of the gap.

- **Show:** [fig_replicate.png](../results/injection/extensions/replicate/fig_replicate.png).
- **Say:** the question changes in the fresh arm.
- **Careful:** the figure is on main, but use it only once its clean-row cohort has been verified. Otherwise keep it as a backup slide or drop it.

### 5 · Monitorability

**Claim:** A trace can be true at every step while the answer is driven by a prompt fact we changed.

- **Show:** a **Qwen3-14B-only** plot from the audited e4 rows: after the fact swap, a continuation ends on the foil in 102/102 clean rows, against 0/102 with no swap. The full table is under *Context swap* below.
- **Label:** text-prefill.
- **Do not use:** the current mixed-model [fig_ctxswap.png](../results/injection/text_route/e4_scale/fig_ctxswap.png), or any Qwen3-30B-A3B context-swap count. Its raw summary, README/findings and row reconstruction do not agree yet.

### 6 · Repair

**Claim:** When the model keeps reasoning, it often repairs a false step. Repeated false steps can be harder to recover from.

- **Show:** [repeated.png](../results/corruption/repeated/repeated.png), plus one small number from [stats/FINDINGS.md](../results/injection/extensions/stats/FINDINGS.md).
- **Label:** the model and the text-prefill route.
- **Careful:** keep this separate from the forced-readout claims.

### 7 · Internal passes

**Claim:** More internal passes can get more out of the same partial trace. In the exact 3-pass readout, the entities and their order matter more than punctuation.

- **Show:** Milly's [fig_loops.png](../results/loops/fig_loops.png), plus a 2×2 table (which Inkling wrote the text × which Inkling reads it) from `origin/milly/loops` at `b879a1c`.
- **Key number:** the same 3-pass text scores 57/80 with a 3-pass reader and 31/80 with a 1-pass reader.
- **Label:** n=80, and that 1 pass is outside Inkling's usual setting.
- **Status:** the full 1/3/5-pass square has landed since this outline was written (4,800/4,800 scored rows). See the [square README](../results/loops/square/README.md) and the checkpoint's slide 4.

### 8 · What this does and does not show

**Claim:** These experiments measure how the answer depends on the trace under defined edits. They do not give full access to hidden computation.

- **Show:** one compact takeaways graphic covering necessity, faithfulness and monitorability, with cohort sizes and a visible text-prefill / exact-replay key.
- **End on:** the most reliable claim and one unresolved test.

Together the eight slides use a puzzle graph, an edit schematic, four measured plots, a context-swap comparison, a repair figure and a loop-count visualization.

## Numbers to quote exactly

Copy these as written, with their route and n. Do not round them or pool them.

### Qwen3-1.7B ablation · exact replay

30 held-out puzzles, hops 1–5.

| Trace shown to the model | Correct |
| --- | --- |
| Full | 29/30 |
| 30% deleted | 29/30 |
| 30% replaced (matched) | 29/30 |
| Empty | 15/30 |

- Empty minus full: **−46.7 pp** (95% item bootstrap, −63.3 to −30.0).
- The 30% edits keep the same answer label as the full trace on all 30 items.

### False-step readout · exact replay (Qwen3-1.7B)

| Edit | Forced answer = foil |
| --- | --- |
| False **last** step | 12/22 |
| True control | 0/22 |
| False **earlier** step | 1/36 (18 items, overlapping the last-step group) |

- The facts stay visible.
- This is a forced four-choice readout, not a natural continuation.

### Hosted headline, after the answer-leak filter · text-prefill

| Model | False last step followed | True control |
| --- | --- | --- |
| Qwen3-32B | 284/329 (86%, Wilson 82–90) | 4/1024 |
| Inkling 2 Mini | 84/295 (28%, Wilson 24–34) | 4/815 |

- Parse failures are excluded, and Inkling's exclusions are substantial.

### Inkling internal passes · exact replay

| Test | 1 pass | 3 passes |
| --- | --- | --- |
| Full trace | 118/120 | 120/120 |
| Continue after entities are masked | 49/80 | 80/80 |
| Reading the same partial 3-pass text | 31/80 | 57/80 |

- All 31 one-pass misses in the masked-entity test hit the 4096-token cap. None were wrong answers.

3-pass forced readout on the partial trace, by edit:

| Edit to the trace | Correct |
| --- | --- |
| None (identity) | 57/80 |
| Punctuation or layout changes | 55–58/80 |
| Matched punctuation deletion | 53/80 |
| Shuffle, reverse or entity edits | lower than identity |

- 1 pass is off-distribution. Do not generalize from this single task.

### Context swap · text-prefill (Qwen3-14B only)

| Qwen3-14B | Fact swapped | Control |
| --- | --- | --- |
| Continuation ends on the foil | 102/102 | 0/102 |
| Forced readout picks the foil | 80/102 | 0/102 |

- The 22 other forced-readout rows in the swap arm are 21 parse failures and 1 other answer.
- Qwen3-30B-A3B is excluded: its counts conflict across source files and joins.

## Build and open-check

1. Use committed figures wherever their model, route and cohort match the slide.
2. Rebuild the three-method schematic:

   ```sh
   python writeup/method_figure.py --out .runs/presentation
   ```

3. Rebuild the exact forced-readout figure:

   ```sh
   python writeup/plot_preanswer.py
   ```

4. Export a local PDF backup and open it on the presentation device.
5. Check every label, route and denominator.
6. Save the exact PDF path and the submission confirmation to the team board.
