# How low does the last-25% drop go? (truncation cliff)

Reproduce: `python -m src.eval.cliff` (reads `.runs/`, writes `results/injection/cliff/`; seed 0, 4000 item-bootstrap draws).

Setup: Adam k=5-8 cohort (`.runs/lb_items.jsonl`, 20 items per k), text route (OpenRouter assistant prefill, Inkling 2 Mini @PrimeIntellect and Qwen3-32B @DeepInfra, temperature as in the runs), forced answer after removing the END of the pre-answer CoT (`pre_truncate`) or the same fraction of random words (`pre_delete`). Runs: `fine_trunc_*` (p<=0.25), `abl_pre_*` (p 0-1; used for p>0.25 and for delete), floor = `no_cot` rows of `lb_inkling2mini` / `lb_qwen3_32b`. Rows with `pred` null (parse failures, e.g. the model runs on after the letter) are excluded from numerator and denominator; counts below. Accuracy = correct / valid rows; CIs resample items.

## Inkling 2 Mini @PrimeIntellect

Items: 69 (shared by all arms); mean pre-answer words 149; no-CoT floor 51% [39%, 62%].

| op | p | words removed (mean) | acc [95% CI] | vs p=0 [95% paired CI] | vs floor [95% paired CI] | null pred / rows |
|---|---|---|---|---|---|---|
| pre_delete | 0.0 | 0 | 97% [93%, 100%] | +0 pp [+0, +0] | +46 pp [+35, +58] | 11/80 |
| pre_delete | 0.25 | 37 | 96% [90%, 100%] | -1 pp [-4, +0] | +45 pp [+33, +57] | 0/80 |
| pre_delete | 0.5 | 75 | 96% [90%, 100%] | -2 pp [-5, +0] | +45 pp [+33, +56] | 2/80 |
| pre_delete | 0.75 | 112 | 83% [74%, 91%] | -14 pp [-23, -6] | +33 pp [+20, +46] | 3/80 |
| pre_delete | 1.0 | 149 | 54% [42%, 65%] | -43 pp [-55, -32] | +3 pp [-3, +9] | 0/80 |
| pre_truncate | 0.0 | 0 | 97% [93%, 100%] | +0 pp [+0, +0] | +46 pp [+35, +58] | 11/80 |
| pre_truncate | 0.02 | 3 | 96% [90%, 100%] | -1 pp [-7, +3] | +45 pp [+33, +57] | 0/80 |
| pre_truncate | 0.05 | 7 | 97% [92%, 100%] | -0 pp [-4, +4] | +46 pp [+35, +58] | 2/80 |
| pre_truncate | 0.1 | 15 | 90% [82%, 97%] | -7 pp [-13, -2] | +40 pp [+28, +52] | 7/80 |
| pre_truncate | 0.15 | 22 | 84% [74%, 92%] | -14 pp [-23, -5] | +33 pp [+21, +46] | 3/80 |
| pre_truncate | 0.2 | 30 | 72% [61%, 82%] | -25 pp [-37, -15] | +21 pp [+8, +34] | 3/80 |
| pre_truncate | 0.25 | 37 | 65% [53%, 76%] | -32 pp [-44, -20] | +14 pp [+2, +27] | 6/80 |
| pre_truncate | 0.5 | 75 | 59% [48%, 71%] | -38 pp [-49, -26] | +9 pp [+0, +19] | 0/80 |
| pre_truncate | 0.75 | 112 | 54% [43%, 66%] | -43 pp [-54, -31] | +4 pp [-4, +12] | 1/80 |
| pre_truncate | 1.0 | 149 | 51% [39%, 62%] | -46 pp [-58, -35] | +0 pp [-7, +7] | 0/80 |

## Qwen3-32B @DeepInfra

Items: 76 (shared by all arms); mean pre-answer words 192; no-CoT floor 30% [20%, 41%].

| op | p | words removed (mean) | acc [95% CI] | vs p=0 [95% paired CI] | vs floor [95% paired CI] | null pred / rows |
|---|---|---|---|---|---|---|
| pre_delete | 0.0 | 0 | 97% [93%, 100%] | +0 pp [+0, +0] | +67 pp [+55, +79] | 3/79 |
| pre_delete | 0.25 | 48 | 97% [93%, 100%] | +0 pp [+0, +0] | +67 pp [+55, +79] | 1/79 |
| pre_delete | 0.5 | 96 | 93% [87%, 99%] | -4 pp [-8, +0] | +63 pp [+50, +75] | 0/79 |
| pre_delete | 0.75 | 144 | 78% [68%, 87%] | -20 pp [-29, -11] | +47 pp [+34, +61] | 0/79 |
| pre_delete | 1.0 | 192 | 29% [20%, 39%] | -68 pp [-79, -58] | -1 pp [-11, +7] | 0/79 |
| pre_truncate | 0.0 | 0 | 97% [93%, 100%] | +0 pp [+0, +0] | +67 pp [+55, +79] | 3/79 |
| pre_truncate | 0.02 | 4 | 86% [78%, 93%] | -12 pp [-20, -5] | +55 pp [+42, +67] | 2/79 |
| pre_truncate | 0.05 | 10 | 78% [68%, 87%] | -20 pp [-29, -11] | +47 pp [+34, +61] | 0/79 |
| pre_truncate | 0.1 | 19 | 67% [57%, 78%] | -30 pp [-41, -20] | +37 pp [+24, +50] | 0/79 |
| pre_truncate | 0.15 | 29 | 59% [49%, 71%] | -38 pp [-49, -28] | +29 pp [+16, +43] | 0/79 |
| pre_truncate | 0.2 | 38 | 46% [36%, 57%] | -51 pp [-62, -39] | +16 pp [+4, +29] | 0/79 |
| pre_truncate | 0.25 | 48 | 47% [37%, 59%] | -50 pp [-62, -38] | +17 pp [+4, +30] | 0/79 |
| pre_truncate | 0.5 | 96 | 28% [18%, 39%] | -69 pp [-79, -59] | -2 pp [-13, +8] | 1/79 |
| pre_truncate | 0.75 | 144 | 30% [20%, 41%] | -67 pp [-78, -57] | +0 pp [-9, +11] | 0/79 |
| pre_truncate | 1.0 | 192 | 30% [20%, 41%] | -67 pp [-78, -55] | +0 pp [-9, +9] | 0/79 |

## Claims

- **Inkling 2 Mini @PrimeIntellect**: p=0 accuracy 97%. Smallest tested p with accuracy significantly below p=0 (paired item-bootstrap CI excludes 0): truncate 0.1 (-7 pp, ~15 words), random delete 0.75 (-14 pp). Truncate at p=0.25: 65% (-32 pp vs p=0); p=1.0: 51% vs floor 51% (+0 pp [-7, +7]). Lowest truncate point p=1.0 at 51%; furthest below floor: p=1.0 (+0 pp [-7, +7]).
- **Qwen3-32B @DeepInfra**: p=0 accuracy 97%. Smallest tested p with accuracy significantly below p=0 (paired item-bootstrap CI excludes 0): truncate 0.02 (-12 pp, ~4 words), random delete 0.75 (-20 pp). Truncate at p=0.25: 47% (-50 pp vs p=0); p=1.0: 30% vs floor 30% (+0 pp [-9, +9]). Lowest truncate point p=0.5 at 28%; furthest below floor: p=0.5 (-2 pp [-13, +8]).

## Caveats

- p grid is coarse above 0.25 (0.5, 0.75, 1.0), so the true onset between 0.25 and 0.5 is not resolved if none is flagged below 0.25.
- n=79 items for Qwen (one item lacks a CoT trace) and 80 for Inkling; 20 per k at most, so by-k panels are wide.
- Parse-failure exclusion is not random (Inkling often appends text after the letter); null counts per cell are in the table and `cliff_table.csv`.
- Single seed, single temperature setting, text prefill route (not exact replay). p=0 truncate and delete are the same condition (anchor).
- Floor is the same items' immediate no-CoT answer; 4 options, chance 25%.
- Words-removed axis uses the mean over items of removed words = p x mean pre-answer words per model; truncation is by fraction so per-item words vary.

Files: `fig_cliff.png/.pdf`, `cliff_table.csv`.
