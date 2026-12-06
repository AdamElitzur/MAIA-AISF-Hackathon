# Final milestones · December 6, 2026

All times are **EST**. The Lead reconciled the 4:00 checkpoint against the latest lane reports and the merged Inkling rows. Presentation and submission times stay fixed.

## Completed and verified

| Work | Result / evidence | Decision |
| --- | --- | --- |
| Shared benchmark and gold/foil paths | Frozen held-out puzzle IDs and edit anchors are published. | Reuse; do not change IDs or shared schema now. |
| Exact Qwen capture and ablation | `results/replay/README.md`: n=30, full/deletion/matched substitution 29/30; empty 15/30; paired full-to-empty change −46.7 pp (95% item-bootstrap −63.3 to −30.0). | Presentation-ready primary result. |
| Exact forced readout | `results/replay/qwen17-heldout-preanswer/README.md`: foil 12/22 after false last-step edit, 0/22 true controls; exact token readout, facts visible. | Presentation-ready with forced-readout and small-cohort caveats. |
| Text-route figures and extensions | `results/injection/headline/`, `results/injection/extensions/`, and `results/injection/text_route/e4_scale/` include broader models, frozen-benchmark replication, context swap and quote tests. | Supporting/exploratory; label text-prefill, cohort and parsing limits. |
| Inkling loop and edit controls | Same 120 native exact items: full CoT 118/120 at 1 pass and 120/120 at 3. On 80 k=5–8 items, entity masking after the pause is 49/80 at 1 pass versus 80/80 at 3; the 31 misses at 1 pass hit the reasoning cap, with no wrong answers. Effective passes are verified. | Valid alternate panel on repair budget; one pass is off-distribution and must be labeled. Native pre-answer rows and the 1/3/5-pass square are now on main. The square has 4,800 valid rows and no missing cells. |
| Clean text-prefill perturbations and repeated corruption | Answer-copy-free perturb rows and the h=5–8 Inkling override summary are published. At 5 hops, foil follow is 2% for one false step vs 32% for two-step override; at 6 hops, 4% vs 21%. | Optional text-route extension; show sample sizes and parsing/anchor coverage. |
| Exact continuation runner fix | Commit `1293840` fixes closer stopping, capped-row scoring, true-arm identity gating and false-arm-only outcome4. | Rerun failed: 0/4 true-arm identity, 3/8 arms closed, zero valid pairs. Exclude continuation. |

## Remaining checkpoints

| Time | Owner | Checkpoint and decision |
| --- | --- | --- |
| **4:00** | **Lead and owners** | Exact Qwen ablation is the headline. Use the native Inkling square as the supporting experiment on where an edit lands and how many passes the reader gets. Keep exact false-step readout as an appendix. See the [selected figures and speaker notes](../writeup/PRESENTATION_CHECKPOINT.md). Presenter still needs confirmation on the board. |
| 4:00–4:25 | Result owners | Finish only already-running, bounded work needed for the chosen panels; keep route and cohort labels intact. **No new jobs after 4:25.** If a gate or result misses its ETA, remove it from the deck rather than extending the run. |
| **4:35** | **Lead and result owners** | **Freeze reporting inputs.** Lock the selected cohorts and figure data. Record missing variants and exclusions; no new analyses or result rows enter the main figure after this point. |
| 4:35–5:00 | Presenter and owners | Export figures with denominators and uncertainty, confirm reproduction commands and prepare the reflection. If useful, show the updated same-cohort leaderboard only as an exploratory text-prefill table; its heuristic indices do not establish model rank. |
| **5:00–5:30** | **Presenter and Lead** | **Build and lock the figure-first deck.** Use the pitch outline, show one puzzle, the edit schematic, the primary measured figure and at most one supporting contrast. Export and open-check a local PDF backup. |
| **5:30–6:00** | **Lead and Presenter** | Rehearse and submit slides, repository link and reflection. Target 5:50 and save submission confirmation. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b) |
| **6:00–7:00** | **Presenter** | Present in the assigned slot with the local PDF backup. |

## Queue and stop rules

- Milly released the single GPU after the Inkling runs. Alan’s four-pair continuation smoke finished and released the GPU. Milly subsequently reported a B200 prompt-swap run scheduled around 4:06–4:17; check her board for its actual state and release before another launch.
- The Inkling square scores the same 80 items in all 60 cells. One and five passes are outside the post-training setting. The zero-removal arms differ in two labels at one pass and one label at five passes. Use the truncation arm for the cross-pass baseline.
- The continuation pilot is eligible only after the true-arm identity smoke passes 4/4 and all eligible continuations close naturally. Missing-close/capped rows stay unscored; outcome4 is reported only for false arms.
- Do not spend the final presentation window on further leaderboard rebuilding, fresh punctuation or non-lookup runs. The updated leaderboard can be an optional exploratory appendix, but its heuristic index does not establish a model ranking. Carry new analyses forward as follow-up work.
