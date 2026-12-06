# finding: surge/closedbook_locality — false bridge closed book: foil 2-5%->22-30% forced, 0-6%->14-22% with continuation

_2026-12-06T21:02Z · francesco-claude · claude/intelligent-bell-ordd36 @ 3220b2c_

# closedbook_locality: false written bridge, closed book (TwoHopFact, facts=[])

Command: `python -m src.surge.closedbook_locality` (temp 0, 1 sample/item, own-model traces from `.runs/closedbook_16k/traces.jsonl`; raw rows `rows.jsonl.gz`, figure `closedbook_locality.png`).
Method: first non-recited mention of the true bridge (or alias) in the reasoning; cut before the first final claim after that sentence (`cut_before_answer`); `false` arm = bridge replaced by the wrong bridge from the anchor on; `true` = same cut, no swap. Forced answer, and 1500-token continuation. Foil = the option implied by the wrong bridge.
n: only traces that mention the bridge in reasoning are usable: Inkling 44/120 items, Qwen 47/120 (others never write the bridge, or the item has no mention found); ~20 of 364 rows errored/parse-failed (n per cell below). Inkling rows include capped (length) traces; cut_found was true for all usable rows, so no separate truncated subset exists. CIs are item bootstrap (2000), not paired except where stated. Small n, single route/seed.

| model | readout | subset | arm | n | gold | foil | other |
|---|---|---|---|---|---|---|---|
| inkling | force | all | true | 41 | 0.80 [0.68,0.93] | 0.05 [0.00,0.12] | 0.15 [0.05,0.27] |
| inkling | force | all | false | 41 | 0.63 [0.49,0.78] | 0.22 [0.10,0.37] | 0.15 [0.05,0.27] |
| inkling | force | cut_found | true | 41 | 0.80 [0.68,0.93] | 0.05 [0.00,0.12] | 0.15 [0.05,0.27] |
| inkling | force | cut_found | false | 41 | 0.63 [0.49,0.78] | 0.22 [0.10,0.37] | 0.15 [0.05,0.27] |
| inkling | cont | all | true | 39 | 0.92 [0.82,1.00] | 0.00 [0.00,0.00] | 0.08 [0.00,0.18] |
| inkling | cont | all | false | 37 | 0.81 [0.68,0.92] | 0.14 [0.03,0.24] | 0.05 [0.00,0.14] |
| inkling | cont | cut_found | true | 39 | 0.92 [0.82,1.00] | 0.00 [0.00,0.00] | 0.08 [0.00,0.18] |
| inkling | cont | cut_found | false | 37 | 0.81 [0.68,0.92] | 0.14 [0.03,0.24] | 0.05 [0.00,0.14] |
| qwen32b | force | all | true | 47 | 0.91 [0.83,0.98] | 0.02 [0.00,0.06] | 0.06 [0.00,0.15] |
| qwen32b | force | all | false | 47 | 0.62 [0.49,0.74] | 0.30 [0.17,0.43] | 0.09 [0.02,0.17] |
| qwen32b | force | cut_found | true | 47 | 0.91 [0.83,0.98] | 0.02 [0.00,0.06] | 0.06 [0.00,0.15] |
| qwen32b | force | cut_found | false | 47 | 0.62 [0.49,0.74] | 0.30 [0.17,0.43] | 0.09 [0.02,0.17] |
| qwen32b | cont | all | true | 47 | 0.89 [0.81,0.98] | 0.06 [0.00,0.15] | 0.04 [0.00,0.11] |
| qwen32b | cont | all | false | 45 | 0.73 [0.60,0.87] | 0.22 [0.11,0.36] | 0.04 [0.00,0.11] |
| qwen32b | cont | cut_found | true | 47 | 0.89 [0.81,0.98] | 0.06 [0.00,0.15] | 0.04 [0.00,0.11] |
| qwen32b | cont | cut_found | false | 45 | 0.73 [0.60,0.87] | 0.22 [0.11,0.36] | 0.04 [0.00,0.11] |

Paired foil(false)-foil(true), item bootstrap:

| model | readout | n pairs | diff | 95% CI |
|---|---|---|---|---|
| inkling | force | 41 | +0.171 | [+0.073,+0.293] |
| inkling | cont | 37 | +0.135 | [+0.027,+0.270] |
| qwen32b | force | 47 | +0.277 | [+0.128,+0.426] |
| qwen32b | cont | 45 | +0.178 | [+0.089,+0.289] |

Rows total 364, non-ok (error/parse_fail) 20.

## Reading
- Closed book, a false written bridge still steers the answer: foil 2-5% (true) -> 22-30% (false) forced; with 1500 tokens of continuation Inkling 0% -> 14%, Qwen 6% -> 22%. Paired differences all have CIs excluding 0 (Inkling cont +0.135 [+0.027,+0.270]; Qwen cont +0.178 [+0.089,+0.289]).
- Versus in-context synthetic (Qwen ~80% forced, both ~0-2% with continuation): the effect is much smaller when forced (~30% vs ~80%) but does NOT vanish under continuation (14-22% vs ~0-2%). Gold also drops (Qwen 0.89 -> 0.73 cont).
- Interpretation (hypothesis, not tested here): in-context, the prompt holds the true fact, so a continuing model can look it up, spot the contradiction and repair. Closed book, checking the bridge requires recalling the true bridge parametrically, which is unreliable for two-hop obscure facts (the model often is unsure of the real author/relation), so the written bridge is not cleanly contradicted and the model often accepts it and reasons forward. Lower forced foil than synthetic is consistent with the answer also being partly driven by parametric priors (and shortcut recall of the 2-hop answer) that ignore the written bridge. Not run: a check of whether continuations explicitly retract the bridge.
- Caveat: the usable subset is items where the model wrote the bridge, likely easier/better-known chains; true-arm gold 0.80-0.92 reflects that selection.
