# Final milestones · December 6, 2026

All times are **EST**. Status below was audited at **3:32 p.m.** against fetched `main` at `0271214` and the current collaboration board. Presentation and submission times stay fixed.

## Completed and verified

| Work | Result / evidence | Decision |
| --- | --- | --- |
| Shared benchmark and gold/foil paths | Frozen held-out puzzle IDs and edit anchors are published. | Reuse; do not change IDs or shared schema now. |
| Exact Qwen capture and ablation | `results/replay/README.md`: n=30, full/deletion/matched substitution 29/30; empty 15/30; paired full-to-empty change −46.7 pp (95% item-bootstrap −63.3 to −30.0). | Presentation-ready primary result. |
| Exact forced readout | `results/replay/qwen17-heldout-preanswer/README.md`: foil 12/22 after false last-step edit, 0/22 true controls; exact token readout, facts visible. | Presentation-ready with forced-readout and small-cohort caveats. |
| Text-route figures and extensions | `results/injection/headline/`, `results/injection/extensions/`, and `results/injection/text_route/e4_scale/` include broader models, frozen-benchmark replication, context swap and quote tests. | Supporting/exploratory; label text-prefill, cohort and parsing limits. |
| Exact continuation runner fix | Commit `1293840` fixes closer stopping, capped-row scoring, true-arm identity gating and false-arm-only outcome4. | Code fix is in; behavioral rerun is not yet verified. |

## Remaining checkpoints

| Time | Owner | Checkpoint and decision |
| --- | --- | --- |
| 3:32–3:50 | Milly; Adam on CPU | Milly's board update reports the 3-pass Inkling config verified, full traces 120/120, and an immediate arm needing option-text rescoring (71/120 were not bare letters). The edit/readout batch and 1-pass arm were still in progress. Adam's repeated-corruption summary uses existing shards. Do not duplicate either run. Publish raw/result paths, counts, route and exact command as soon as each is ready. |
| Before 4:00 | Alan / Lead | If a separate GPU allocation is confirmed available, run the 4-pair exact continuation identity smoke with the fixed runner. Require identity match 4/4 and natural close on every eligible row. Stop on any failure; only then run held-out pairs. Include the `--chain` extension only if time and capacity remain. The old failed pilot stays excluded. |
| **4:00** | **Lead and owners** | **Consolidate.** Select the exact ablation as the primary headline and the exact forced-readout as the default supporting panel. Add one text-prefill context-tamper or loop panel only if its controls, parser and denominator are complete. Record a runnable command, artifact path, complete/missing counts, limitations and presenter. |
| 4:00–4:25 | Result owners | Finish only already-running, bounded work needed for the chosen panels; keep route and cohort labels intact. **No new jobs after 4:25.** If a gate or result misses its ETA, remove it from the deck rather than extending the run. |
| **4:35** | **Lead and result owners** | **Freeze reporting inputs.** Lock the selected cohorts and figure data. Record missing variants and exclusions; no new analyses or result rows enter the main figure after this point. |
| 4:35–5:00 | Presenter and owners | Export figures with denominators and uncertainty, confirm reproduction commands and prepare the reflection. If useful, show the updated same-cohort leaderboard only as an exploratory text-prefill table; its heuristic indices do not establish model rank. |
| **5:00–5:30** | **Presenter and Lead** | **Build and lock the figure-first deck.** Use the pitch outline, show one puzzle, the edit schematic, the primary measured figure and at most one supporting contrast. Export and open-check a local PDF backup. |
| **5:30–6:00** | **Lead and Presenter** | Rehearse and submit slides, repository link and reflection. Target 5:50 and save submission confirmation. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b) |
| **6:00–7:00** | **Presenter** | Present in the assigned slot with the local PDF backup. |

## Queue and stop rules

- The latest Milly note reports an active B200 run for the 1/3-pass comparison; it says the H100 is untouched. Confirm release on the board before using shared capacity. A separate Alan allocation was reported by Francesco, but the Lead must verify that it is actually separate and available before scheduling the continuation rerun.
- The 1/3-pass comparison is eligible only with verified effective pass counts, the same items and answer scoring that handles option-text outputs. Until then it is not a loop-effect result.
- The continuation pilot is eligible only after the true-arm identity smoke passes 4/4 and all eligible continuations close naturally. Missing-close/capped rows stay unscored; outcome4 is reported only for false arms.
- Do not spend the final presentation window on further leaderboard rebuilding, fresh punctuation or non-lookup runs. The updated leaderboard can be an optional exploratory appendix, but its heuristic index does not establish a model ranking. Carry new analyses forward as follow-up work.
