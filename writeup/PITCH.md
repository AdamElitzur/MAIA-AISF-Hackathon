# Presentation prep · How much reasoning must a model write down?

Build and lock the figure-first deck **5:00–5:30 p.m. EST**. Submit slides, the repository link and a short reflection by **6:00**. The integrated [shared results page](../results/SHARED_RESULTS.md) is the current figure index and eight-slide evidence outline. Keep exact native replay and hosted text-prefill clearly separated.

Use the [4:00 Lead checkpoint](PRESENTATION_CHECKPOINT.md) for the selected five-slide sequence. The figures below are available for an appendix.

## Extended figure index

| Slide | Claim | Figure or visual |
| --- | --- | --- |
| **1. The task** | A multi-hop lookup puzzle has a gold path and a plausible foil path. | Use Adam’s playground screenshot or draw entities as nodes and facts as edges; highlight gold/foil paths. Label the synthetic task. |
| **2. Last-step locality** | A forced answer reads the last written intermediate more often than earlier steps or a true control. | `results/injection/headline/fig1_last_step.png`; add the clean-only rates from `results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md`. Label OpenRouter text-prefill, models, valid n and parse exclusions. Add exact Qwen 12/22 vs 0/22 as a separate inset only if route labels fit. |
| **3. Necessity and position** | Empty reasoning hurts; random deletion is less damaging than removing the end of the trace. | Pair `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` (exact Qwen3-1.7B: 29/30 vs 15/30) with `results/injection/headline/fig2_ablation.png` (text-prefill: 50% tail cut vs random delete). Mark the two cohorts and routes separately. |
| **4. The trace as a running record** | A partial chain can underperform a fresh sub-question; restating the current chain state can recover much of the gap. | `results/injection/extensions/replicate/fig_replicate.png` once the branch is merged and its clean-cut cohort is verified. State that the question changes in the fresh arm. If it is not on main by 4:10, use this as a backup slide or drop it. |
| **5. Monitorability** | A true written trace can coexist with an answer driven by changed prompt facts. | Use a Qwen3-14B-only plot from the audited e4 rows: clean continuation 102/102 foil after fact swap vs 0/102 no-swap; forced readout 80/102 vs 0/102. Do not use the current mixed-model `fig_ctxswap.png` or any Qwen3-30B-A3B context-swap count until the raw summary, README/findings and row reconstruction agree. This is text-prefill. |
| **6. Repair** | A false step often gets repaired when the model keeps reasoning, while repeated false steps can be harder to recover from. | `results/corruption/repeated/repeated.png` plus one small numeric callout from `results/injection/extensions/stats/FINDINGS.md`; identify the model and text-prefill route. Keep it separate from forced-readout claims. |
| **7. Internal passes** | More internal passes can extract more from the same partial written trace; the entities and their order matter more than punctuation in the native 3-pass readout. | Milly’s `results/loops/fig_loops.png` plus a 2×2 writer/reader table from `origin/milly/loops` at `b879a1c`. Same 3-pass text: 57/80 with a 3-pass reader vs 31/80 with a 1-pass reader. Label n=80 and the one-pass distribution shift. The full 1/3/5-pass ablation square is still in flight. |
| **8. What this does and does not show** | These experiments measure answer dependence under defined interventions, not full access to hidden computation. | One compact takeaways graphic: necessity, faithfulness and monitorability; show cohort sizes and a visible text-route/exact-route key. End with the most reliable claim and one unresolved test. |

This outline uses a puzzle graph, edit schematic, four measured plots, a context-swap comparison, a repair figure and a loop-count visualization. Drop a slide rather than squeeze caveats or merge different routes into one rate.

## Exact labels to preserve

- **Qwen3-1.7B exact ablation:** n=30 held-out, hops 1–5; full/deletion30/matched replacement30 each 29/30, empty 15/30; paired empty-minus-full −46.7 pp (95% item-bootstrap −63.3 to −30.0). The 30% edits preserve the full answer label on all 30 items.
- **Exact false-step readout:** 12/22 foil after last-step false edit vs 0/22 true control; earlier edits 1/36 over 18 items overlapping the last-step group. Facts remain visible; this is a forced four-choice readout, not natural continuation.
- **Hosted headline after answer-leak filtering:** Qwen3-32B 284/329 (86%, Wilson 82–90); Inkling 2 Mini 84/295 (28%, 24–34). True controls are 4/1024 and 4/815. Parse failures are excluded and Inkling exclusions are substantial. Text-prefill route.
- **Inkling native exact passes:** full CoT 118/120 at 1 pass and 120/120 at 3. Continue-after-entity-mask is 49/80 at 1 pass vs 80/80 at 3; all 31 one-pass misses hit the 4096-token cap, with no wrong answers. In the 3-pass pre-answer forced readout, identity is 57/80; punctuation/layout arms are 55–58/80 and matched-punctuation deletion is 53/80, while shuffle/reverse/entity interventions reduce accuracy. A 3-pass reader scores 57/80 on the same partial text vs 31/80 for a 1-pass reader. One pass is off-distribution; do not generalize this single task.
- **Context swap:** use Qwen3-14B only: 102/102 continuation foil vs 0/102 control; forced 80/102 foil, 21 parse failures and 1 other in the swap arm vs 0/102 foil control. Text-prefill. Qwen3-30B-A3B is excluded because its counts conflict across source files and joins.

## Build and open-check

Use committed figures where their model, route and cohort match the slide. Rebuild the three-method schematic with:

```sh
python writeup/method_figure.py --out .runs/presentation
```

Rebuild the exact forced-readout figure with `python writeup/plot_preanswer.py`. Export a local PDF backup, open it on the presentation device, and check every label, route and denominator. Save the exact PDF path and submission confirmation to the team board.
