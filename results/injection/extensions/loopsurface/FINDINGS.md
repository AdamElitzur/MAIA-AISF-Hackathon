# Passes x % reasoning cut surface (committed rows only, no new model calls)

Data owner: **Milly** (loops lane). Rows: `results/loops/square/rows.jsonl` (run square-20261206-154621) and `results/loops/native/forced_pre_rows.jsonl` (run forced-20261206-153542). Model: Inkling varloop `TML-d24-varloop-research`, native exact tokens, temperature 0, hops 5-8, 80 items, one forced letter, chance 25%. Build: `python3 results/injection/extensions/loopsurface/build_surface.py` -> `surface.csv` (x/n, Wilson 95%), `paired.csv` (item bootstrap, 4000 resamples, seed 0), `fig_surface.png`.

**CoT condition for every number:** the same 3-pass-written trace, cut before its first answer claim (median 29% into the trace), then `sq_truncate` (keep first 1-p of words) or `sq_delete` (delete random p of words), thinking closed, one letter forced. Only the reader's pass count (1/3/5) varies.

## Headline
At 3 reader passes accuracy falls with cut size, much faster for tail truncation than random deletion. Cutting 25% of words: truncation 38/80 (47.5%) vs deletion 52/80 (65.0%). Both reach chance (20/80) at 100%. Dropping from 3 to 1 pass costs about 30 points with no cut and the gap shrinks to 0 at 100% cut. Going from 3 to 5 passes changes nothing detectable (paired differences within about +-0.1 everywhere).

## Cross-tab claims, verified
- "31/57/57 of 80 at 1/3/5 passes": confirmed, but it is the p=0 cell (trace cut at first answer claim, nothing else removed): sq_truncate p=0 = 31, 57, 57 of 80; sq_delete p=0 = 31, 57, 56 of 80.
- "48% vs 65% at 3 passes": confirmed, at p=25%: truncation 38/80 = 47.5%, random deletion 52/80 = 65.0%.

## Cells that have rows (all n=80, all status ok, none unparsed)
Writer 3 passes, reader 1/3/5 passes, 10 cut levels (0, 2, 5, 10, 15, 20, 25, 50, 75, 100%) x 2 arms = 60 cells. Full x/n with Wilson intervals in `surface.csv`. Selected (reader 1 / 3 / 5):

| cut | truncate | delete |
|---|---|---|
| 0% | 31 / 57 / 57 | 31 / 57 / 56 |
| 10% | see csv; 3 vs 1: +0.275 [+0.15,+0.40] | 3 vs 1: +0.30 [+0.175,+0.425] |
| 25% | 3 vs 1: +0.20 [+0.075,+0.325] | 3 vs 1: +0.263 [+0.15,+0.375] |
| 50% | 22 / 30 / 30 | 32 / 48 / 44 |
| 100% | 20 / 20 / 22 | 20 / 20 / 22 |

Paired item bootstrap (n_paired=80): 3 vs 1 passes at 0% cut +0.325 [+0.20,+0.45] (both arms); at 50% truncate +0.10 [-0.01,+0.21], delete +0.20 [+0.09,+0.31]; at 100% 0.00. 5 vs 3: all 20 contrasts have intervals spanning 0 except 100% cut (+0.025 [0,+0.06], 2 items; trivial).

Writer x reader at the pre-answer cut with no extra edit (`pre_identity`, forced_pre rows, n=80): writer1/reader1 22/80, writer1/reader3 32/80, writer3/reader1 31/80, writer3/reader3 57/80.

## Missing cells to complete the surface (not run)
1. Writer passes 1 and 5 with the p-grid: only writer 3 was swept over p. Writer 1 exists only at the single pre-answer cut (above). Writer 5: no rows at all.
2. Reader 5 with writer 1 (no rows); only writer 3 x reader 5 exists.
3. The 3-pass trace is the only writer for the p-grid, so "1 vs 3 reader passes" is confounded with a 3-pass-written trace (off-distribution reader).
4. Hops 1-4 not in the p-grid (k5-8 only).

Command that fills cells 1-2 (needs Modal and a trace source run for each writer pass count; not available in this shell, not run): `modal run src/loops/modal_app.py --action square --src-run <run with writer-1 traces> --loops 5,3,1` and the same with a writer-5 source run. Existing 3-pass square: `--src-run loops-20261206-152301 --loops 5,3,1`. Note `--action run` currently takes `--loops 3,1` for writers (`src/loops/modal_app.py`); a 5-pass writer run needs `--loops 5` there first.

## Caveats
Accuracy is read after a single forced letter, so floors are 25%. 1 and 5 passes are off the 3-pass post-training distribution. One model, one seed per deletion mask. Not a causal claim about reliance beyond this readout. No model calls were made; every number is recounted from rows.
