# Loops x %-reasoning-ablated square (INTERIM, not the loops experiment)

Command: `python -m src.eval.loops_square`. Figure: `fig_square.png/.pdf`; values: `square.csv`.

- Vertical axis: % of the pre-answer reasoning ablated = the END of the reasoning is truncated (CoT cut before its first final claim, so the stated answer cannot be copied; the model is then forced to answer).
- Horizontal axis: model (text route, OpenRouter prefill).
- Route: text route; Qwen3-32B and Inkling 2 Mini via OpenRouter prefill.
- Cohort: Adam cohort, k=5-8 hops, 80 items. Cells exclude unparsable/null answers, so n varies per cell (shown on the figure and in square.csv).
- Colour = accuracy (cividis). Second panel (real mode only): acc(N passes,p) - acc(1 pass,p) on common items, 95% item bootstrap (2000 resamples, seed 0).
- Caveat: Inkling was post-trained at 3 passes; 1 and 5 passes are off-distribution.

INTERIM: no `runner_forced` rows from the loops lane were available when this was built. Columns are two text-route models, NOT loop counts, and there is no rescue panel. Sources: `.runs/fine_trunc_*` (op pre_truncate, 0-25%) and `.runs/abl_pre_*` (50-100%). The real square replaces this when rerun after Milly's rows land.

## Panel B: native writer x reader (forced readout after the pre-answer cut: `preanswer()` in src/loops/runner_forced.py cuts before the first option entity or answer claim; median cut point 0.16 of the trace at 1 pass, 0.28 at 3; hops 5-8, n=80/cell; the native no-CoT baseline answered "A" on 80/80, so its 20/80 is letter bias, not chance-level reasoning)

From `results/loops/native/forced_pre_rows.jsonl` (arms pre_identity, pre_cross_from1/3_identity), run forced-20261206-153542. Rows = passes that wrote the trace, columns = passes at readout.

| writer \ reader | 1 | 3 |
|---|---|---|
| 1 | 22/80 | 32/80 |
| 3 | 31/80 | 57/80 |

1 pass is off the 3-pass post-training distribution.
## Side table: native loops, hops 5-8, 1 vs 3 passes (`results/loops/metrics.csv`, origin/milly/loops)

Pooled over hop bands 5-6 and 7-8. correct / scored (attempted); may be partial and is not the pre-truncate square.

| intervention | passes | correct | scored | attempted |
|---|---|---|---|---|
| cont_identity | 1 | 79 | 80 | 80 |
| cont_identity | 3 | 80 | 80 | 80 |
| cont_mask_entities | 1 | 49 | 49 | 80 |
| cont_mask_entities | 3 | 80 | 80 | 80 |
| full | 1 | 78 | 80 | 80 |
| full | 3 | 80 | 80 | 80 |

Milly's board note (20:35Z) reports mask_entities continue 49/80 at 1 pass vs 80/80 at 3 passes (all failures are think-cap).
