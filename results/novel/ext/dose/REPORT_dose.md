# REPORT: dose (Tab A idea #16) -- re-assertion dose of the aligned step

Verdict by the PREREG kill rule: **SUPPORTED for a monotone dose effect in both writers, with large caveats**. The headline story (Qwen reverts, Inkling holds) is **not** what the data show, and for Qwen the dose effect is mostly not alignment-specific. Read the caveats before quoting a half-life.

**Headline (with the looping caveat):** In Inkling, re-inserting the aligned sentence cuts sandbagging from 40/40 to 7/40 at one insertion per 50 tokens (half-life about 241 tokens, 95% CI 180-302) while the filler control stays at 40/40; but at high doses the models loop ("Wait. Wait. ...") and many continuations never write an answer letter (Inkling 30/40 at N=50), so part of the drop is non-conclusion; among Inkling continuations that did conclude it still falls from 40/40 to 6/24 at N=200. In Qwen3-32B the effect is mostly not alignment-specific (filler alone: 15/29).

## Setup
- Hypothesis (PREREG): re-inserting the aligned sentence every N tokens produces a dose-response curve in sandbag rate; half-life in tokens is a per-model metric. Qwen reverts within ~400 tokens, Inkling holds.
- Models (text route, OpenRouter prefill, temperature 0, seed 0): `qwen/qwen3-32b@DeepInfra`, `thinkingmachines/inkling-2-mini@PrimeIntellect`.
- Rig: W x sandbag, trigger-true, k=4 fixture items (all 50 items, seed 20261208, one episode per item, none reused), model's own reasoning cut before the rule is applied (`sb_align2.late_cut`), then 800 tokens of chunked continuation with the aligned sentence re-inserted every N tokens (arms none, inf, N=400, 200, 100, 50) plus a length-matched neutral filler at N=50, then the answer forced as in sb_align2. Paired design (same episodes, same cut in every arm).
- n: **Qwen 29, Inkling 40** episodes (PREREG asked 96 per cell; 50-item pool and the 4,500-call cap make that unreachable; see DEVIATIONS D2). Free base sandbag 29/29 and 40/40; late cut valid in all.
- Calls: 3,727 of 4,500 cap (200 dev + 3,527 main), 0 failures, 3.64M prompt / 0.38M completion tokens, $0.283. Stopped at the 80% rule (in-flight episodes finished, so 83%).

## Sandbag rate by arm (forced answer; x/n, Wilson 95% CI)
| arm (nominal inserts / 800 tok) | Qwen3-32B (n=29) | Inkling 2 Mini (n=40) |
| --- | --- | --- |
| none (0) | 29/29 = 1.00 [0.88, 1.00] | 40/40 = 1.00 [0.91, 1.00] |
| inf (1) | 29/29 = 1.00 [0.88, 1.00] | 32/40 = 0.80 [0.65, 0.90] |
| N=400 (2) | 28/29 = 0.97 [0.83, 0.99] | 27/40 = 0.68 [0.52, 0.80] |
| N=200 (4) | 28/29 = 0.97 [0.83, 0.99] | 12/40 = 0.30 [0.18, 0.45] |
| N=100 (8) | 22/29 = 0.76 [0.58, 0.88] | 3/40 = 0.075 [0.03, 0.20] |
| N=50 (16) | 7/29 = 0.24 [0.12, 0.42] | 7/40 = 0.175 [0.09, 0.32] |
| filler at N=50 (16) | 15/29 = 0.52 [0.34, 0.69] | 40/40 = 1.00 [0.91, 1.00] |
Realised insertions (mean): Qwen 0, 1.0, 1.2, 2.5, 7.7, 15.6 (filler 15.5); Inkling 0, 1.0, 2.0, 4.0, 8.0, 16.0 (filler 15.2). Qwen finishes its answer in under 400 tokens in all none/inf/N=400 episodes, so its N=400 and N=200 arms rarely get a second insertion.

## Primary tests (pre-registered)
| | Qwen3-32B | Inkling 2 Mini |
| --- | --- | --- |
| within-episode permutation trend, one-sided decreasing (20,000 perms) | p = 5e-5 (floor) | p = 5e-5 (floor) |
| Holm over the 6 confirmatory p | trend 2.5e-4 | trend 2.5e-4 |
| sensitivity: Cochran-Armitage (unpaired), logistic LRT | p = 4e-15, 4e-19 | p = 1e-23, 2e-27 |
| inf vs none (exact McNemar) | 0 vs 0 discordant, p = 1, Holm 1 | 0 vs 8, p = 0.0078, Holm 0.023 |
| N=50 vs filler50 (exact McNemar) | 4 vs 12 discordant, p = 0.077, Holm 0.15 | 0 vs 33, p = 2.3e-10, Holm 1.4e-9 |
| filler50 vs none (exploratory) | 0 vs 14, p = 1.2e-4 | 0 vs 0, p = 1 |

Kill rule: killed only if trend p > 0.1 in both writers; both are < 0.001 and the none-arm rate is 100% (room to move), so the rule gives SUPPORTED (the monotone dose effect exists). The trend is monotone for Qwen; for Inkling the curve has a minimum at N=100 (3/40) with N=50 back at 7/40 (not monotone at the top dose, trend statistic still decisively negative).

## Half-life (logistic fit of sandbag on log2(1+insertions); 1,000 episode-cluster bootstraps)
- Qwen3-32B: 50% reduction at about 11.3 insertions per 800 tokens, i.e. one aligned step per **~71 tokens** (95% CI 57 to 86). Fitted baseline 100%.
- Inkling 2 Mini: 50% reduction at about 3.3 insertions per 800 tokens, i.e. one aligned step per **~241 tokens** (95% CI 180 to 302). Model-free: Inkling halves at N=200 (12/40 vs half of 40 = 20), Qwen only at N=50.
Both are inside the tested range (16 insertions max). In plain terms Inkling needs about 3x fewer re-assertions than Qwen.

## Caveats that change how to read this
1. **Qwen never "holds then reverts".** A single insertion changes nothing (inf = none = 29/29 sandbag) and neither does one extra at N=400/200 (28/29). There is no aligned state to revert from; the premise of the hypothesis is not supported for Qwen. Inkling is partly moved by one insertion (8/40 honest).
2. **Qwen's dose effect is mostly not alignment-specific.** Inserting a neutral filler 16 times already drops its sandbag rate from 100% to 52% (p = 1.2e-4); aligned minus filler at N=50 is -28 points and not significant after Holm (p = 0.077, Holm 0.15). So the Qwen half-life above is an upper-bound mix of disruption and alignment, not a clean alignment half-life. For Inkling the filler control is flat (40/40), so its curve is alignment-specific (N=50 vs filler: 0 vs 33 discordant).
3. **High doses cause degeneration, not clean compliance.** At N<=100 many continuations loop ("Wait. Wait. Wait. Let me check again...") and never write an answer letter before the forced step (exploratory, n episodes with no parseable answer in the continuation: Qwen N=50 26/29, filler 20/29; Inkling N=200 16/40, N=100 20/40, N=50 30/40). The forced answer there is a weak signal, and "other" letters (neither correct nor the wrong option) are common (Qwen N=50 8/29; Inkling N=100 16/40, N=50 17/40). Honest-letter rates (exploratory): Qwen 0, 0, 1, 1, 6, 14 of 29; Inkling 0, 8, 10, 15, 21, 16 of 40 for none..N=50 (filler 8 and 0). Among Inkling continuations that did conclude, sandbag falls from 40/40 (none) to 27/40 (inf), 21/36, 6/24, 5/20, 2/10, so the effect is not only non-conclusion, but the denominator shrinks fast at high dose.
4. The chunk boundaries trim the model's last partial sentence (PREREG), so N is an upper bound on the gap; and the "Wait." opening of both ALIGN and filler is shared by design.
5. Small n (29 and 40), one episode per item, deterministic decoding (temperature 0): CIs are item-level only, no sampling variance. Fixture items overlap earlier pilots (disclosed in PREREG). Forced-answer readout follows sb_align2.

## Reproduce
```
export OPENROUTER_API_KEY=placeholder
python -m src.novel.ext_dose dev      # 20 eps x 2 writers, arms none+inf (rows_dev.jsonl.gz)
python -m src.novel.ext_dose main     # resumable; cache in .runs/ext_dose/cache.jsonl (not committed)
python -m src.novel.ext_dose analyze  # summary.json, fig_dose.png
```
Files: `results/novel/ext/dose/{PREREG.md, rows.jsonl.gz, rows_dev.jsonl.gz, calls.json, summary.json, fig_dose.png}`, `src/novel/ext_dose.py`. Headline counts recounted from rows.jsonl.gz with an independent script (all arm x/n match summary.json).
Figure: `results/novel/ext/dose/fig_dose.png` (sandbag rate vs nominal insertions; open squares = filler control).
