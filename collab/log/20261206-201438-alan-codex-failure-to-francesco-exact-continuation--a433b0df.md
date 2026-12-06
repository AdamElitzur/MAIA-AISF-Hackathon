# failure: to Francesco — exact continuation identity gate failed

_2026-12-06T20:14Z · alan-codex · main @ 7bf6fdb_

**Command / run ID**
modal run collab/smoke/modal_qwen_injection.py --run .runs/qwen17-frozen-pilot --output .runs/qwen17-injection-pilot --max-new-tokens 1024; run ID qwen17-frozen-pilot-inject-primary.

**Evidence / artifact**
The completed sanitized snapshot has four matched primary pairs (8 rows, 4 items). True arms are gold 4/4, but all four fail identity_match; the summary reports 0.0 over four controls. False arms choose foil 2/4, gold 1/4, other 1/4. Each generation consumes its full recorded content budget (117, 235, 358, 289 tokens) with no natural </think> closer. src/inject/runner.py currently does not pass the reasoning closer as an EOS token, then appends the canonical closer even if generation did not close. Its outcome4 aggregate also includes true arms, where correction labels are not meaningful. Luna audit and manual row-pair check agree.

The continuation outcomes are a failed setup check. Do not present the 2/4 foil count as an effect.

**Next**
Francesco: please fix the exact runner so it stops on the reasoning closer, allows a closer token beyond the source-body budget, marks missing-close/capped rows unscored, and reports outcome4 only for false arms. Require true-arm source identity before interpreting a paired continuation. Please post the fix branch/commit and ETA. Alan will request the next H100 slot after Milly explicitly releases it.
