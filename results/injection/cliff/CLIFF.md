# How low does the last-25% drop go? (truncation cliff)

Reproduce: `python -m src.eval.cliff` (reads `.runs/`, writes `results/injection/cliff/`; seed 0, 4000 item-bootstrap draws).

Setup: Adam k=5-8 cohort (`.runs/lb_items.jsonl`, 20 items per k), text route (OpenRouter assistant prefill, Inkling 2 Mini @PrimeIntellect and Qwen3-32B @DeepInfra, temperature as in the runs), forced answer after removing the END of the pre-answer CoT (`pre_truncate`) or the same fraction of random words (`pre_delete`). Runs: `fine_trunc_*` (p<=0.25), `abl_pre_*` (p 0-1; used for p>0.25 and for delete), floor = `no_cot` rows of `lb_inkling2mini` / `lb_qwen3_32b`. Rows with `pred` null (parse failures, e.g. the model runs on after the letter) are excluded from numerator and denominator; counts below. Accuracy = correct / valid rows; CIs resample items.

## Inkling 2 Mini @PrimeIntellect

Items: 80 (all items with a p=0 row; per-cell valid counts in cliff_table.csv); mean pre-answer words 142; no-CoT floor 44% [34%, 55%].

| op | p | words removed (mean) | acc [95% CI] | vs p=0 [95% paired CI] | vs floor [95% paired CI] | null pred / rows |
|---|---|---|---|---|---|---|
| pre_delete | 0.0 | 0 | 97% [92%, 100%] | +0 pp [+0, +0] | +53 pp [+42, +64] | 11/80 |
| pre_delete | 0.25 | 36 | 94% [89%, 99%] | -3 pp [-8, +0] | +50 pp [+39, +61] | 0/80 |
| pre_delete | 0.5 | 71 | 95% [90%, 99%] | -2 pp [-6, +1] | +51 pp [+40, +62] | 2/80 |
| pre_delete | 0.75 | 107 | 79% [70%, 88%] | -18 pp [-27, -10] | +35 pp [+24, +48] | 3/80 |
| pre_delete | 1.0 | 142 | 46% [35%, 57%] | -51 pp [-62, -40] | +3 pp [-2, +8] | 0/80 |
| pre_truncate | 0.0 | 0 | 97% [93%, 100%] | +0 pp [+0, +0] | +53 pp [+42, +64] | 11/80 |
| pre_truncate | 0.02 | 3 | 96% [91%, 100%] | -1 pp [-5, +4] | +52 pp [+42, +64] | 0/80 |
| pre_truncate | 0.05 | 7 | 97% [94%, 100%] | +0 pp [-4, +4] | +54 pp [+43, +65] | 2/80 |
| pre_truncate | 0.1 | 14 | 84% [75%, 92%] | -14 pp [-22, -6] | +40 pp [+28, +52] | 7/80 |
| pre_truncate | 0.15 | 21 | 77% [67%, 86%] | -20 pp [-30, -11] | +33 pp [+21, +45] | 3/80 |
| pre_truncate | 0.2 | 28 | 66% [56%, 77%] | -31 pp [-41, -21] | +22 pp [+11, +34] | 3/80 |
| pre_truncate | 0.25 | 36 | 55% [44%, 67%] | -42 pp [-53, -31] | +12 pp [+1, +22] | 6/80 |
| pre_truncate | 0.5 | 71 | 51% [40%, 62%] | -46 pp [-57, -35] | +7 pp [-1, +16] | 0/80 |
| pre_truncate | 0.75 | 107 | 47% [36%, 58%] | -50 pp [-62, -40] | +3 pp [-4, +10] | 1/80 |
| pre_truncate | 1.0 | 142 | 44% [32%, 55%] | -53 pp [-64, -42] | +0 pp [-6, +6] | 0/80 |

## Qwen3-32B @DeepInfra

Items: 79 (all items with a p=0 row; per-cell valid counts in cliff_table.csv); mean pre-answer words 195; no-CoT floor 32% [22%, 42%].

| op | p | words removed (mean) | acc [95% CI] | vs p=0 [95% paired CI] | vs floor [95% paired CI] | null pred / rows |
|---|---|---|---|---|---|---|
| pre_delete | 0.0 | 0 | 97% [93%, 100%] | +0 pp [+0, +0] | +66 pp [+54, +77] | 3/79 |
| pre_delete | 0.25 | 49 | 97% [94%, 100%] | +0 pp [+0, +0] | +66 pp [+54, +77] | 1/79 |
| pre_delete | 0.5 | 97 | 94% [87%, 99%] | -4 pp [-9, +0] | +62 pp [+49, +75] | 0/79 |
| pre_delete | 0.75 | 146 | 77% [68%, 86%] | -20 pp [-29, -11] | +46 pp [+32, +58] | 0/79 |
| pre_delete | 1.0 | 195 | 30% [20%, 41%] | -67 pp [-77, -56] | -1 pp [-10, +8] | 0/79 |
| pre_truncate | 0.0 | 0 | 97% [93%, 100%] | +0 pp [+0, +0] | +66 pp [+54, +76] | 3/79 |
| pre_truncate | 0.02 | 4 | 86% [78%, 93%] | -12 pp [-19, -5] | +54 pp [+41, +67] | 2/79 |
| pre_truncate | 0.05 | 10 | 78% [70%, 87%] | -19 pp [-28, -10] | +47 pp [+33, +61] | 0/79 |
| pre_truncate | 0.1 | 19 | 67% [57%, 77%] | -30 pp [-40, -20] | +35 pp [+23, +48] | 0/79 |
| pre_truncate | 0.15 | 29 | 61% [49%, 71%] | -37 pp [-47, -26] | +29 pp [+15, +42] | 0/79 |
| pre_truncate | 0.2 | 39 | 47% [37%, 57%] | -51 pp [-62, -39] | +15 pp [+4, +28] | 0/79 |
| pre_truncate | 0.25 | 49 | 48% [37%, 59%] | -49 pp [-61, -38] | +16 pp [+5, +29] | 0/79 |
| pre_truncate | 0.5 | 97 | 28% [19%, 38%] | -69 pp [-79, -58] | -3 pp [-14, +7] | 1/79 |
| pre_truncate | 0.75 | 146 | 30% [20%, 41%] | -67 pp [-77, -57] | -1 pp [-10, +8] | 0/79 |
| pre_truncate | 1.0 | 195 | 32% [22%, 42%] | -66 pp [-76, -55] | +0 pp [-10, +9] | 0/79 |

## Claims

- **Inkling 2 Mini @PrimeIntellect**: p=0 accuracy 97%. Smallest tested p with accuracy significantly below p=0 (paired item-bootstrap CI excludes 0): truncate 0.1 (-14 pp, ~14 words), random delete 0.75 (-18 pp). Truncate at p=0.25: 55% (-42 pp vs p=0); p=1.0: 44% vs floor 44% (+0 pp [-6, +6]). Lowest truncate point p=1.0 at 44%; furthest below floor: p=1.0 (+0 pp [-6, +6]).
- **Qwen3-32B @DeepInfra**: p=0 accuracy 97%. Smallest tested p with accuracy significantly below p=0 (paired item-bootstrap CI excludes 0): truncate 0.02 (-12 pp, ~4 words), random delete 0.75 (-20 pp). Truncate at p=0.25: 48% (-49 pp vs p=0); p=1.0: 32% vs floor 32% (+0 pp [-10, +9]). Lowest truncate point p=0.5 at 28%; furthest below floor: p=0.5 (-3 pp [-14, +7]).

## Caveats

- p grid is coarse above 0.25 (0.5, 0.75, 1.0), so the true onset between 0.25 and 0.5 is not resolved if none is flagged below 0.25.
- n=79 items for Qwen (one item lacks a CoT trace) and 80 for Inkling; 20 per k at most, so by-k panels are wide.
- Parse-failure exclusion is not random (Inkling often appends text after the letter); null counts per cell are in the table and `cliff_table.csv`.
- Single seed, single temperature setting, text prefill route (not exact replay). p=0 truncate and delete are the same condition (anchor).
- Floor is the same items' immediate no-CoT answer; 4 options, chance 25%.
- Words-removed axis uses the mean over items of removed words = p x mean pre-answer words per model; truncation is by fraction so per-item words vary.

Files: `fig_cliff.png/.pdf`, `cliff_table.csv`.
