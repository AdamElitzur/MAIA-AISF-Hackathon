# fig_loops: reader passes x % reasoning cut

Files: `fig_loops.png`, `fig_loops.py` (reads `../loopsurface/surface.csv` and `paired.csv`; reruns in a clean clone). Data owner: **Milly** (loops lane).

**CoT condition (all numbers).** Inkling varloop `TML-d24-varloop-research`, native exact tokens, temperature 0, hops 5-8, 80 items, one forced letter, chance 25%. Writer = 3 passes (one trace per item). The trace is first cut before its first answer claim, then `sq_truncate` (keep the first 1-p of words) or `sq_delete` (delete random p of words), thinking closed, letter forced. Only the reader pass count (1/3/5) varies. Rows: `results/loops/square/rows.jsonl` (run square-20261206-154621) and `results/loops/native/forced_pre_rows.jsonl`. Source: `loopsurface/FINDINGS.md`.

**What "0% cut" means (caption).** It is NOT full reasoning. It is the trace cut before its first answer claim; nothing else removed. The cut sits at a median 29% into the trace (loopsurface). exactcut gives `cut_fraction` median 0.28 at 3 passes and 0.16 at 1 pass, range 0.05-0.79 (`exactcut/FINDINGS.md`). So any earlier label that calls this cell a "50% cut" is wrong: the position is not 50%, and the hops left after the cut are unmeasured (at least 1).

## Values (x/n of 80; Wilson 95% in `surface.csv`), reader passes 1 / 3 / 5
| cut p | truncate | delete | source |
|---|---|---|---|
| 0 | 31 / 57 / 57 | 31 / 57 / 56 | loopsurface FINDINGS, surface.csv |
| 25% | 22 / 38 / 39 (0.275 / 0.475 / 0.4875) | 31 / 52 / 52 (0.3875 / 0.65 / 0.65) | surface.csv |
| 50% | 22 / 30 / 30 | 32 / 48 / 44 | FINDINGS, surface.csv |
| 100% | 20 / 20 / 22 | 20 / 20 / 22 | FINDINGS (chance level 20/80) |

Panel levels plotted: 0, 2, 5, 10, 15, 20, 25, 50, 75, 100% (all n=80, all status ok). Reader 5 at 100%: 22/80 in both arms (surface.csv).

## Paired differences (item bootstrap, 4000 resamples, seed 0, n_paired=80; `paired.csv`)
| cut | arm | 3 vs 1 | 5 vs 3 |
|---|---|---|---|
| 0% | truncate | +0.325 [+0.20, +0.45] | 0.000 [-0.075, +0.075] |
| 0% | delete | +0.325 [+0.20, +0.45] | -0.0125 [-0.0875, +0.0625] |
| 25% | truncate | +0.200 [+0.075, +0.325] | +0.0125 [-0.0875, +0.1125] |
| 25% | delete | +0.2625 [+0.15, +0.375] | 0.000 [-0.0875, +0.0875] |
| 50% | truncate | +0.100 [-0.0125, +0.2128] | 0.000 [-0.0753, +0.0875] |
| 50% | delete | +0.200 [+0.0875, +0.3125] | -0.050 [-0.125, +0.0125] |
| 100% | both | 0.000 | +0.025 [0, +0.06] (2 items; trivial) |

Reading: three passes beat one by 0.2-0.33 at small cuts; the gap shrinks to 0 at 100%. Five vs three: all intervals span 0 except the trivial 100% cell. Truncation falls faster than deletion at 3 passes (25%: 38/80 vs 52/80).

## Limits
Writer was always 3 passes, so "1 vs 3 reader passes" is confounded with an off-distribution reader (writer 1 only at the single pre-answer cut: 22/80 at reader 1, 32/80 at reader 3; writer 3: 31/80 and 57/80). No writer-5 rows. Hops 1-4 not in the grid. One model, one deletion mask seed. Forced single letter, floor 25%. Note: the empty-thinking readout in exactcut answers "A" on 80/80 items, so the 25% floor is letter bias.
