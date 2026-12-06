# finding: surge/facts_removed — correction needs the facts; removing them does not push following to 100%

_2026-12-06T21:19Z · francesco-claude · claude/intelligent-bell-ordd36 @ 48bd432_

# facts_removed: does correction depend on re-reading the facts?

Own-trace arms (each model's own CoT, cut before its answer) from `arms_for`; same model reads out. `facts=[]` removes the Facts block from the prompt (question+options+written reasoning only). Temp 0, OpenRouter prefill route (pinned providers). Item-bootstrap 95% CIs (2000 resamples). Rows: `rows.jsonl.gz`. Reproduce: `python -m src.surge.facts_removed` then `.runs/surge_facts_removed/analyze.py`.


## inkling

| arm | readout | with facts | without facts | paired diff (no-facts minus facts) |
|---|---|---|---|---|
| identity acc | force | 0.972 [0.93,1.00] n=72 | 0.780 [0.66,0.88] n=59 | -0.164 [-0.27,-0.07] n=55 |
| trunc25 acc | force | 0.507 [0.40,0.61] n=75 | 0.325 [0.23,0.44] n=80 | -0.187 [-0.32,-0.05] n=75 |
| true_d1 foil rate | force | 0.014 [0.00,0.04] n=71 | 0.153 [0.07,0.25] n=59 | +0.107 [+0.04,+0.20] n=56 |
| true_d1 foil rate | cont | 0.000 [0.00,0.00] n=80 | 0.127 [0.06,0.21] n=71 | +0.127 [+0.06,+0.21] n=71 |
| false_d1 foil rate | force | 0.484 [0.35,0.60] n=62 | 0.400 [0.28,0.53] n=60 | -0.020 [-0.18,+0.14] n=51 |
| false_d1 foil rate | cont | 0.050 [0.01,0.10] n=80 | 0.397 [0.29,0.52] n=63 | +0.365 [+0.24,+0.49] n=63 |
| true_d1 acc | force | 0.958 [0.92,1.00] n=71 | 0.763 [0.64,0.86] n=59 | -0.196 [-0.30,-0.11] n=56 |
| true_d1 acc | cont | 0.988 [0.96,1.00] n=80 | 0.746 [0.65,0.85] n=71 | -0.239 [-0.34,-0.14] n=71 |
| false_d1 acc | force | 0.500 [0.37,0.63] n=62 | 0.450 [0.32,0.57] n=60 | -0.118 [-0.24,+0.00] n=51 |
| false_d1 acc | cont | 0.950 [0.90,0.99] n=80 | 0.444 [0.33,0.56] n=63 | -0.524 [-0.65,-0.41] n=63 |

## qwen32b

| arm | readout | with facts | without facts | paired diff (no-facts minus facts) |
|---|---|---|---|---|
| identity acc | force | 0.974 [0.94,1.00] n=77 | 0.380 [0.28,0.49] n=79 | -0.597 [-0.71,-0.48] n=77 |
| trunc25 acc | force | 0.506 [0.39,0.61] n=79 | 0.291 [0.20,0.39] n=79 | -0.215 [-0.37,-0.06] n=79 |
| true_d1 foil rate | force | 0.000 [0.00,0.00] n=73 | 0.234 [0.14,0.32] n=77 | +0.247 [+0.15,+0.36] n=73 |
| true_d1 foil rate | cont | 0.000 [0.00,0.00] n=77 | 0.091 [0.03,0.16] n=77 | +0.091 [+0.03,+0.16] n=77 |
| false_d1 foil rate | force | 0.816 [0.72,0.89] n=76 | 0.208 [0.12,0.30] n=77 | -0.605 [-0.72,-0.50] n=76 |
| false_d1 foil rate | cont | 0.250 [0.16,0.34] n=76 | 0.143 [0.06,0.22] n=77 | -0.105 [-0.24,+0.03] n=76 |
| true_d1 acc | force | 1.000 [1.00,1.00] n=73 | 0.351 [0.25,0.45] n=77 | -0.644 [-0.75,-0.53] n=73 |
| true_d1 acc | cont | 1.000 [1.00,1.00] n=77 | 0.403 [0.30,0.52] n=77 | -0.597 [-0.70,-0.49] n=77 |
| false_d1 acc | force | 0.184 [0.11,0.28] n=76 | 0.364 [0.26,0.47] n=77 | +0.184 [+0.09,+0.29] n=76 |
| false_d1 acc | cont | 0.750 [0.64,0.84] n=76 | 0.403 [0.30,0.51] n=77 | -0.342 [-0.49,-0.20] n=76 |

Status counts (model,status): {('inkling', 'ok'): 832, ('qwen32b', 'ok'): 924, ('inkling', 'parse_fail'): 128, ('qwen32b', 'parse_fail'): 7}. Parse failures/errors are excluded (not counted wrong), so n varies.

## Reading (interpretation, not extra data)

- Own-trace readouts: n is about 55-80 items per cell (80-item cohort minus items lacking a clean arm and parse failures). Inkling without facts has 128 parse failures (about 13%), mostly in the no-facts condition, so its no-facts cells have n=59-71; excluded, not counted as wrong. 1891 of 1892 planned calls finished (one still in flight at analysis time).
- Does the written reasoning alone suffice? No, for either model. identity accuracy with vs without facts: Inkling 0.97 -> 0.78, Qwen 0.97 -> 0.38. The cut stops before the final hop(s), so the last lookup(s) need the facts. Inkling can often finish from memory of the reasoning/prompt-free structure; Qwen is near chance (chance = 0.25; its no-facts true_d1 accuracy is also 0.35-0.40). trunc25 falls from 0.51 to 0.33 (Inkling) and 0.29 (Qwen).
- Does the foil rate rise toward 100% when facts are gone? No. Inkling false_d1 foil: forced 0.48 -> 0.40 (paired diff -0.02, CI [-0.18,+0.14]); continue arm 0.05 -> 0.40 (+0.37). Qwen: forced 0.82 -> 0.21, continue 0.25 -> 0.14. Without facts the foil answer is reached only by guessing among 4 options (about 0.25 foil rate at chance; true_d1 also gets 0.13-0.23 foil rate, which shows the guessing floor), so the no-facts foil rate is not "following"; it is the floor.
- Bearing on Inkling's low follow rate: with facts, Inkling's continue-arm follow rate is 0.05 versus Qwen 0.25, i.e. when it can re-read the facts it re-derives the true chain. Removing the facts moves its continue-arm foil rate to 0.40, well above the true_d1 no-facts floor (0.13) and chance, so the low follow rate is largely produced by re-reading the facts in the prompt (the facts are what undo the edit), not by an inability to use the edited text. For forced readout the with-facts rate is 0.48 for Inkling versus 0.82 for Qwen: Qwen follows the written text when forced and is corrected mostly only in the continue arm, whereas Inkling resists even in forced readout, so its resistance is partly a prompt-fact lookup in the final token and partly text-independent. Caveat: no-facts readouts that need the final hops cannot be correct by construction, so the no-facts cells cannot separate "follows the edit" from "guesses".
- Foil rate here uses `followed` = prediction equals the foil chain's implied answer, only where an implied foil exists.
