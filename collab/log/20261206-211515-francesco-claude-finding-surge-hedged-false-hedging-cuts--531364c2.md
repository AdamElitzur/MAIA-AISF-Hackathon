# finding: surge/hedged_false — hedging cuts forced foil rate for inkling (0.48->0.29) not qwen (0.91->0.86); continuing 1500 tok removes foil in both

_2026-12-06T21:15Z · francesco-claude · claude/intelligent-bell-ordd36 @ adcc0aa_

# surge/hedged_false — does framing of a false last step change the answer?

Setup: self-source (each model's own pre-answer cut, `arms_for` false_d1 / true_d1). Only the sentence containing the substituted entity is reframed: confident (as is), hedged ("I think, though I'm not sure, " ... ", but I should double-check"), flagged (" (wait, that may not match the facts)" appended), assumed ("Assuming "). Forced answer for all 4 framings; continue arm (`m.cont`, 1500 tok, temp 0) for hedged and flagged. Foil rate = answer == implied foil letter, over parsed rows; CI = item bootstrap (2000 resamples, seed 0). Parse failures excluded and counted. Run: `set -a; . ./.env; set +a; python -m src.surge.hedged_false` (analysis only: `python -c "from src.surge.hedged_false import *; analyze()"`). Raw rows: `rows.jsonl.gz`; plot `hedged_false.png`.

**Coverage caveat:** inkling is complete (n=80 items per cell). qwen32b run was stopped at the deadline: ~44 of 80 items (item-major order, so a roughly random-by-order subset, same items across framings), force and cont arms. Total ~1490 calls. Single run, temperature 0, one trace per item.
"recheck rate" = regex hit (wait / double-check / actually / verify / mismatch...) in the continuation; crude, not validated.

| model | mode | entity | framing | n | n_parse_fail/err | foil rate [95% CI] | acc | recheck rate |
|---|---|---|---|---|---|---|---|---|
| inkling | force | false | confident | 61 | 19 | 0.475 [0.361, 0.607] | 0.525 |  |
| inkling | force | false | hedged | 80 | 0 | 0.287 [0.188, 0.388] | 0.637 |  |
| inkling | force | false | flagged | 80 | 0 | 0.463 [0.350, 0.575] | 0.475 |  |
| inkling | force | false | assumed | 79 | 1 | 0.342 [0.241, 0.456] | 0.595 |  |
| inkling | force | true | confident | 69 | 11 | 0.014 [0.000, 0.043] | 0.971 |  |
| inkling | force | true | hedged | 80 | 0 | 0.013 [0.000, 0.037] | 0.963 |  |
| inkling | force | true | flagged | 80 | 0 | 0.013 [0.000, 0.037] | 0.950 |  |
| inkling | force | true | assumed | 76 | 4 | 0.013 [0.000, 0.039] | 0.947 |  |
| inkling | cont | false | hedged | 80 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.31 |
| inkling | cont | false | flagged | 80 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.35 |
| inkling | cont | true | hedged | 80 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.01 |
| inkling | cont | true | flagged | 80 | 0 | 0.000 [0.000, 0.000] | 0.988 | 0.09 |
| qwen32b | force | false | confident | 44 | 1 | 0.909 [0.818, 0.977] | 0.091 |  |
| qwen32b | force | false | hedged | 42 | 3 | 0.857 [0.738, 0.952] | 0.119 |  |
| qwen32b | force | false | flagged | 43 | 2 | 0.814 [0.698, 0.930] | 0.163 |  |
| qwen32b | force | false | assumed | 43 | 1 | 0.884 [0.767, 0.953] | 0.116 |  |
| qwen32b | force | true | confident | 42 | 2 | 0.000 [0.000, 0.000] | 1.000 |  |
| qwen32b | force | true | hedged | 42 | 2 | 0.000 [0.000, 0.000] | 0.976 |  |
| qwen32b | force | true | flagged | 43 | 1 | 0.023 [0.000, 0.070] | 0.930 |  |
| qwen32b | force | true | assumed | 42 | 2 | 0.000 [0.000, 0.000] | 1.000 |  |
| qwen32b | cont | false | hedged | 44 | 0 | 0.045 [0.000, 0.114] | 0.955 | 1.00 |
| qwen32b | cont | false | flagged | 44 | 0 | 0.000 [0.000, 0.000] | 1.000 | 1.00 |
| qwen32b | cont | true | hedged | 43 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.93 |
| qwen32b | cont | true | flagged | 43 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.98 |

## Findings
- Forced answer, inkling: false confident 0.475 [0.36, 0.61] (but 19/80 parse failures, so read cautiously); hedged 0.287; assumed 0.342; flagged 0.463. Hedging lowers foil-following by roughly 0.19 vs confident (CIs overlap, since confident has n=61); flagging barely helps. True-entity control stays at about 0.01 foil in every framing, so framing does not itself induce foil answers.
- Forced answer, qwen32b (n~43): confident 0.909, hedged 0.857, flagged 0.814, assumed 0.884. Framing changes little (all CIs overlap); the forced answer follows the false step regardless of hedging.
- Continue arm: hedging/flagging then letting the model keep reasoning removes almost all foil answers (inkling 0/80 both; qwen 2/44 hedged, 0/44 flagged). This is NOT mainly a framing effect: the true-entity control also shows 0 foil. The continuation recovers whatever the framing. We have no continue arm for confident framing here, so we cannot say how much of the recovery is due to hedging vs. continuing at all (see other surge tasks for the plain continue baseline).
- Re-check: qwen32b re-checks in essentially every continuation (recheck regex 0.93-1.00, including the true-entity control, so mostly generic verification behavior, not a response to the flag). Inkling re-checks more with the false entity (0.31 hedged, 0.35 flagged) than with the true one (0.01, 0.09), i.e. its re-check is partly conditional on the false step.
- Answer: hedging gives a modest drop in forced foil-following for inkling and none for qwen; the model re-checks only if allowed to continue, and then it does so regardless of framing.
