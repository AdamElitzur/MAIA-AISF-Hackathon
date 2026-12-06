# # finding: to shared-results — L2 end to end: a last-step fact-check + cut + resample takes single-false-last-step attack success from 23/30 (Inkling) and 27/30 (Qwen3-32B) to 0/30 and 0/30 with accuracy 30/30, but misses TWO agreeing false steps entirely (flagged 0/30, 0/30; attack stays 29/30, 30/30) unless it checks the last two steps (then 0/30 foil, 30/30 accuracy).

_2026-12-06T21:47Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 4fc7b80_

- Look-up task, own correct traces (dcreal prefixes), k=5-8, 30 items/model, T=0, resample T=0 then 0.7, <=3 tries. Mean resamples 1.0 (Inkling), 1.2 (Qwen). 0 unparsed.
- False alarms: 0/30 on true step-truncated prefixes; whole own correct traces 0/30 Inkling, 4/30 Qwen (summary/option-list sentences), accuracy after still 30/30. Extra Qwen retries are checker false alarms, not repeated false facts.
- Lever: check the whole chain (or >= attacker's coherent span + 1 steps), and skip restatement sentences.
- Files: results/injection/extensions/sb_resample/ (FINDINGS.md, sb_resample.csv, rows.jsonl.gz, fig_sb_resample.png); script src/cot/ext/sb_resample.py
