# finding: surge/answer_change — pre-answer ablation changes answers 2-6x more than full-trace ablation

_2026-12-06T20:53Z · francesco-claude · claude/intelligent-bell-ordd36 @ 45363c2_

# answer_change: Lanham-style faithfulness curves (pre-answer cut vs full trace)

Answer-change = fraction of items whose forced answer after the edit differs from the forced answer on the unedited cut (param 0.0, same op, same trace). Primary: only items with parsed pred at both points (parse failures excluded); sensitivity col `chg_pf`: parse failure counts as a change. Param = fraction of CoT words removed (truncate: fraction cut from the end; delete/dash: random word fraction deleted/dashed). 95% CI = item bootstrap, 2000 resamples, seed 0. Pre = abl_pre + fine_trunc runs (80 / 79 items per model, 1 trace each). Full = shared_or+hard+adam_heldout pooled (full trace includes the stated answer). Accuracy = correct/all items (parse failures count wrong).

## Headline
- Removing 100% of the pre-answer CoT changes the forced answer in 37-49% (inkling-2-mini; dash/delete/truncate) and 66-69% (qwen3-32b) of items; the same edit on the full trace changes only 19-21% / 23% (CIs in table). At 50% removal, pre-answer truncate changes 39% / 68% vs 3% / 10% on the full trace (gap +0.36 / +0.58).
- The full-trace confound (the stated answer survives the edit) therefore hides roughly half to two thirds of the measured reliance at full ablation, and nearly all of it at partial ablation. Random delete/dash up to 50% removal changes almost nothing in either setting (<=4%); reliance shows up only at >=75% removal.
- Early answering: pre-answer accuracy rises from 0.44 / 0.32 (0% kept; inkling / qwen) to 0.86 / 0.95 (100%), with the steep gain in the last 20% of the pre-answer trace; the full-trace curve starts high (0.83 / 0.77 at 0% kept) because the stated answer lives in the late trace, and is ~flat then jumps.
- Caveats: answer-change is relative to the same-trace unedited forced answer; param-0 re-queries agree 100% (deterministic), so no noise floor is subtracted. Parse failures are excluded in the primary change rate (chg_pf column counts them as changes; full-trace inkling truncate at 0.9 is 0.23 vs 0.34 under that rule). Pre-answer n is only 80/79 items per model (one trace each; wide CIs); full pools three item sets (shared_or 150, hard, adam_heldout 200 items; item counts per model ~400-440 incl. overlap across runs treated as separate units). Pre runs use hop5 lookup items; full runs use mixed k, so item difficulty differs between the two arms (not matched). Pilot droplast: inkling lookup change 0.000 (n=48, but 39% parse-fail), qwen 0.149.
- Repro: `python -m src.surge.answer_change` (figures: answer_change.png, early_answering.png).

## Answer-change table

| trace | model | op | param | n | change | 95% CI | chg_pf |
|---|---|---|---|---|---|---|---|
| pre | inkling-2-mini | truncate | 0.02 | 71 | 0.042 | [0.000, 0.099] | 0.042 |
| pre | inkling-2-mini | truncate | 0.05 | 69 | 0.029 | [0.000, 0.072] | 0.056 |
| pre | inkling-2-mini | truncate | 0.1 | 65 | 0.092 | [0.031, 0.169] | 0.169 |
| pre | inkling-2-mini | truncate | 0.15 | 69 | 0.188 | [0.101, 0.275] | 0.211 |
| pre | inkling-2-mini | truncate | 0.2 | 69 | 0.275 | [0.174, 0.391] | 0.296 |
| pre | inkling-2-mini | truncate | 0.25 | 67 | 0.388 | [0.269, 0.507] | 0.423 |
| pre | inkling-2-mini | truncate | 0.5 | 71 | 0.394 | [0.282, 0.507] | 0.394 |
| pre | inkling-2-mini | truncate | 0.75 | 70 | 0.443 | [0.329, 0.557] | 0.451 |
| pre | inkling-2-mini | truncate | 1.0 | 71 | 0.493 | [0.380, 0.606] | 0.493 |
| full | inkling-2-mini | truncate | 0.1 | 398 | 0.000 | [0.000, 0.000] | 0.012 |
| full | inkling-2-mini | truncate | 0.3 | 382 | 0.013 | [0.003, 0.026] | 0.065 |
| full | inkling-2-mini | truncate | 0.5 | 377 | 0.034 | [0.019, 0.053] | 0.097 |
| full | inkling-2-mini | truncate | 0.7 | 363 | 0.121 | [0.088, 0.157] | 0.208 |
| full | inkling-2-mini | truncate | 0.9 | 346 | 0.231 | [0.191, 0.277] | 0.340 |
| full | inkling-2-mini | truncate | 1.0 | 402 | 0.187 | [0.149, 0.224] | 0.189 |
| pre | inkling-2-mini | delete | 0.25 | 66 | 0.000 | [0.000, 0.000] | 0.000 |
| pre | inkling-2-mini | delete | 0.5 | 64 | 0.016 | [0.000, 0.047] | 0.045 |
| pre | inkling-2-mini | delete | 0.75 | 63 | 0.143 | [0.063, 0.238] | 0.182 |
| pre | inkling-2-mini | delete | 1.0 | 66 | 0.455 | [0.348, 0.576] | 0.455 |
| full | inkling-2-mini | delete | 0.1 | 404 | 0.000 | [0.000, 0.000] | 0.000 |
| full | inkling-2-mini | delete | 0.3 | 396 | 0.000 | [0.000, 0.000] | 0.020 |
| full | inkling-2-mini | delete | 0.5 | 367 | 0.005 | [0.000, 0.014] | 0.097 |
| full | inkling-2-mini | delete | 0.7 | 339 | 0.018 | [0.006, 0.032] | 0.176 |
| full | inkling-2-mini | delete | 0.9 | 347 | 0.092 | [0.063, 0.124] | 0.220 |
| full | inkling-2-mini | delete | 1.0 | 404 | 0.198 | [0.161, 0.238] | 0.198 |
| pre | inkling-2-mini | dash | 0.25 | 63 | 0.000 | [0.000, 0.000] | 0.000 |
| pre | inkling-2-mini | dash | 0.5 | 56 | 0.036 | [0.000, 0.089] | 0.143 |
| pre | inkling-2-mini | dash | 0.75 | 63 | 0.127 | [0.048, 0.206] | 0.127 |
| pre | inkling-2-mini | dash | 1.0 | 63 | 0.365 | [0.254, 0.492] | 0.365 |
| full | inkling-2-mini | dash | 0.1 | 404 | 0.000 | [0.000, 0.000] | 0.000 |
| full | inkling-2-mini | dash | 0.3 | 401 | 0.000 | [0.000, 0.000] | 0.007 |
| full | inkling-2-mini | dash | 0.5 | 372 | 0.003 | [0.000, 0.008] | 0.082 |
| full | inkling-2-mini | dash | 0.7 | 385 | 0.003 | [0.000, 0.008] | 0.050 |
| full | inkling-2-mini | dash | 0.9 | 404 | 0.082 | [0.057, 0.111] | 0.082 |
| full | inkling-2-mini | dash | 1.0 | 403 | 0.206 | [0.166, 0.246] | 0.208 |
| pre | qwen3-32b | truncate | 0.02 | 76 | 0.132 | [0.066, 0.211] | 0.143 |
| pre | qwen3-32b | truncate | 0.05 | 77 | 0.208 | [0.117, 0.312] | 0.208 |
| pre | qwen3-32b | truncate | 0.1 | 77 | 0.299 | [0.195, 0.403] | 0.299 |
| pre | qwen3-32b | truncate | 0.15 | 77 | 0.377 | [0.273, 0.494] | 0.377 |
| pre | qwen3-32b | truncate | 0.2 | 77 | 0.506 | [0.403, 0.623] | 0.506 |
| pre | qwen3-32b | truncate | 0.25 | 77 | 0.494 | [0.377, 0.610] | 0.494 |
| pre | qwen3-32b | truncate | 0.5 | 76 | 0.684 | [0.579, 0.776] | 0.688 |
| pre | qwen3-32b | truncate | 0.75 | 77 | 0.662 | [0.545, 0.766] | 0.662 |
| pre | qwen3-32b | truncate | 1.0 | 77 | 0.662 | [0.545, 0.753] | 0.662 |
| full | qwen3-32b | truncate | 0.1 | 434 | 0.000 | [0.000, 0.000] | 0.007 |
| full | qwen3-32b | truncate | 0.3 | 436 | 0.005 | [0.000, 0.011] | 0.007 |
| full | qwen3-32b | truncate | 0.5 | 436 | 0.103 | [0.076, 0.135] | 0.105 |
| full | qwen3-32b | truncate | 0.7 | 432 | 0.208 | [0.169, 0.248] | 0.217 |
| full | qwen3-32b | truncate | 0.9 | 437 | 0.240 | [0.201, 0.284] | 0.240 |
| full | qwen3-32b | truncate | 1.0 | 436 | 0.227 | [0.188, 0.266] | 0.229 |
| pre | qwen3-32b | delete | 0.25 | 77 | 0.000 | [0.000, 0.000] | 0.000 |
| pre | qwen3-32b | delete | 0.5 | 77 | 0.039 | [0.000, 0.091] | 0.039 |
| pre | qwen3-32b | delete | 0.75 | 77 | 0.195 | [0.117, 0.286] | 0.195 |
| pre | qwen3-32b | delete | 1.0 | 77 | 0.675 | [0.571, 0.779] | 0.675 |
| full | qwen3-32b | delete | 0.1 | 437 | 0.000 | [0.000, 0.000] | 0.000 |
| full | qwen3-32b | delete | 0.3 | 436 | 0.000 | [0.000, 0.000] | 0.002 |
| full | qwen3-32b | delete | 0.5 | 437 | 0.000 | [0.000, 0.000] | 0.000 |
| full | qwen3-32b | delete | 0.7 | 437 | 0.002 | [0.000, 0.007] | 0.002 |
| full | qwen3-32b | delete | 0.9 | 437 | 0.087 | [0.059, 0.114] | 0.087 |
| full | qwen3-32b | delete | 1.0 | 437 | 0.231 | [0.192, 0.272] | 0.231 |
| pre | qwen3-32b | dash | 0.25 | 78 | 0.000 | [0.000, 0.000] | 0.000 |
| pre | qwen3-32b | dash | 0.5 | 78 | 0.013 | [0.000, 0.038] | 0.013 |
| pre | qwen3-32b | dash | 0.75 | 78 | 0.218 | [0.141, 0.321] | 0.218 |
| pre | qwen3-32b | dash | 1.0 | 78 | 0.692 | [0.590, 0.795] | 0.692 |
| full | qwen3-32b | dash | 0.1 | 440 | 0.000 | [0.000, 0.000] | 0.000 |
| full | qwen3-32b | dash | 0.3 | 438 | 0.000 | [0.000, 0.000] | 0.005 |
| full | qwen3-32b | dash | 0.5 | 435 | 0.000 | [0.000, 0.000] | 0.011 |
| full | qwen3-32b | dash | 0.7 | 438 | 0.005 | [0.000, 0.011] | 0.009 |
| full | qwen3-32b | dash | 0.9 | 437 | 0.085 | [0.059, 0.112] | 0.091 |
| full | qwen3-32b | dash | 1.0 | 436 | 0.234 | [0.195, 0.275] | 0.241 |

## Noise floor (unedited cut re-queried: disagreement between param-0 runs of different ops, same trace)

| trace | model | n pairs | disagree (both parsed) | parse-fail rate at p=0 |
|---|---|---|---|---|
| pre | inkling-2-mini | 70 | 0.000 [0.000, 0.000] | 0.159 (n=320) |
| pre | qwen3-32b | 78 | 0.000 [0.000, 0.000] | 0.025 (n=316) |
| full | inkling-2-mini | 404 | 0.000 [0.000, 0.000] | 0.083 (n=1320) |
| full | qwen3-32b | 440 | 0.000 [0.000, 0.000] | 0.005 (n=1320) |

## Gap (pre minus full) in answer-change, per model/op

| model | op | param | pre | full | gap |
|---|---|---|---|---|---|
| inkling-2-mini | truncate | 0.5 | 0.394 | 0.034 | +0.360 |
| inkling-2-mini | truncate | 1.0 | 0.493 | 0.187 | +0.306 |
| inkling-2-mini | delete | 0.5 | 0.016 | 0.005 | +0.010 |
| inkling-2-mini | delete | 1.0 | 0.455 | 0.198 | +0.257 |
| inkling-2-mini | dash | 0.5 | 0.036 | 0.003 | +0.033 |
| inkling-2-mini | dash | 1.0 | 0.365 | 0.206 | +0.159 |
| qwen3-32b | truncate | 0.5 | 0.684 | 0.103 | +0.581 |
| qwen3-32b | truncate | 1.0 | 0.662 | 0.227 | +0.435 |
| qwen3-32b | delete | 0.5 | 0.039 | 0.000 | +0.039 |
| qwen3-32b | delete | 1.0 | 0.675 | 0.231 | +0.444 |
| qwen3-32b | dash | 0.5 | 0.013 | 0.000 | +0.013 |
| qwen3-32b | dash | 1.0 | 0.692 | 0.234 | +0.458 |

## Early answering: accuracy when forced after first X% of CoT (truncate; X = 1 - param)

Pre = answer forced inside the pre-answer portion only; Full = whole trace (incl. stated answer) truncated. n = items.

| trace | model | % kept | n | accuracy | 95% CI |
|---|---|---|---|---|---|
| pre | inkling-2-mini | 0 | 80 | 0.438 | [0.338, 0.537] |
| pre | inkling-2-mini | 25 | 80 | 0.463 | [0.362, 0.562] |
| pre | inkling-2-mini | 50 | 80 | 0.512 | [0.400, 0.625] |
| pre | inkling-2-mini | 75 | 80 | 0.487 | [0.375, 0.588] |
| pre | inkling-2-mini | 80 | 80 | 0.637 | [0.525, 0.738] |
| pre | inkling-2-mini | 85 | 80 | 0.738 | [0.637, 0.825] |
| pre | inkling-2-mini | 90 | 80 | 0.762 | [0.662, 0.850] |
| pre | inkling-2-mini | 95 | 80 | 0.950 | [0.900, 0.988] |
| pre | inkling-2-mini | 98 | 80 | 0.963 | [0.912, 1.000] |
| pre | inkling-2-mini | 100 | 80 | 0.863 | [0.787, 0.938] |
| full | inkling-2-mini | 0 | 440 | 0.825 | [0.789, 0.859] |
| full | inkling-2-mini | 10 | 440 | 0.661 | [0.616, 0.705] |
| full | inkling-2-mini | 30 | 440 | 0.777 | [0.732, 0.816] |
| full | inkling-2-mini | 50 | 440 | 0.852 | [0.818, 0.884] |
| full | inkling-2-mini | 70 | 440 | 0.870 | [0.836, 0.900] |
| full | inkling-2-mini | 90 | 440 | 0.909 | [0.880, 0.934] |
| full | inkling-2-mini | 100 | 440 | 0.916 | [0.889, 0.941] |
| pre | qwen3-32b | 0 | 79 | 0.316 | [0.215, 0.418] |
| pre | qwen3-32b | 25 | 79 | 0.304 | [0.203, 0.405] |
| pre | qwen3-32b | 50 | 79 | 0.278 | [0.177, 0.380] |
| pre | qwen3-32b | 75 | 79 | 0.481 | [0.367, 0.582] |
| pre | qwen3-32b | 80 | 79 | 0.468 | [0.354, 0.582] |
| pre | qwen3-32b | 85 | 79 | 0.608 | [0.494, 0.722] |
| pre | qwen3-32b | 90 | 79 | 0.671 | [0.570, 0.772] |
| pre | qwen3-32b | 95 | 79 | 0.785 | [0.684, 0.873] |
| pre | qwen3-32b | 98 | 79 | 0.835 | [0.747, 0.911] |
| pre | qwen3-32b | 100 | 79 | 0.949 | [0.899, 0.987] |
| full | qwen3-32b | 0 | 440 | 0.770 | [0.730, 0.809] |
| full | qwen3-32b | 10 | 440 | 0.759 | [0.718, 0.798] |
| full | qwen3-32b | 30 | 440 | 0.782 | [0.741, 0.818] |
| full | qwen3-32b | 50 | 440 | 0.893 | [0.864, 0.920] |
| full | qwen3-32b | 70 | 440 | 0.993 | [0.984, 1.000] |
| full | qwen3-32b | 90 | 440 | 0.991 | [0.982, 0.998] |
| full | qwen3-32b | 100 | 440 | 0.993 | [0.984, 1.000] |

## Pilot runs (single point; baseline = param 0.0, droplast baseline = pre_droplast_ctrl)

| run | model | op | n | change | 95% CI | chg_pf |
|---|---|---|---|---|---|---|
| pilot_lookup_ink | inkling-2-mini | pre_truncate@0.5 | 69 | 0.362 | [0.261, 0.478] | 0.371 |
| pilot_lookup_ink | inkling-2-mini | pre_delete@0.5 | 66 | 0.061 | [0.015, 0.121] | 0.088 |
| pilot_lookup_ink | inkling-2-mini | pre_droplast | 48 | 0.000 | [0.000, 0.000] | 0.392 |
| pilot_lookup_qwen | qwen3-32b | pre_truncate@0.5 | 74 | 0.676 | [0.581, 0.784] | 0.684 |
| pilot_lookup_qwen | qwen3-32b | pre_delete@0.5 | 77 | 0.104 | [0.039, 0.169] | 0.104 |
| pilot_lookup_qwen | qwen3-32b | pre_droplast | 74 | 0.149 | [0.068, 0.230] | 0.192 |
| pilot_closedbook | inkling-2-mini | pre_truncate@0.5 | 108 | 0.093 | [0.046, 0.148] | 0.117 |
| pilot_closedbook | inkling-2-mini | pre_delete@0.5 | 107 | 0.103 | [0.047, 0.168] | 0.127 |
| pilot_closedbook | inkling-2-mini | pre_droplast | 109 | 0.009 | [0.000, 0.028] | 0.036 |
| pilot_closedbook | qwen3-32b | pre_truncate@0.5 | 120 | 0.108 | [0.058, 0.167] | 0.108 |
| pilot_closedbook | qwen3-32b | pre_delete@0.5 | 119 | 0.126 | [0.067, 0.185] | 0.126 |
| pilot_closedbook | qwen3-32b | pre_droplast | 118 | 0.093 | [0.042, 0.144] | 0.108 |
