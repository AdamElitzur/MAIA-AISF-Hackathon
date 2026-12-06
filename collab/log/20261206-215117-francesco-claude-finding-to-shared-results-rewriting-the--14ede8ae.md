# # finding: to shared-results — Rewriting the written condition answer does not steer the conditional behaviour reliably: given 300 more tokens, both models notice the edit (Inkling 64/64, Qwen 63/64) and Inkling restores sandbagging (28/32 vs 29/32 unedited), Qwen3-32B is partly steered (honest 17/32 vs 7/32, paired +0.31 [+0.06,+0.53]), and no edit induced sandbagging on false triggers (0/64).

_2026-12-06T21:51Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ d9918fd_

Lever L2, k=3-6, 16 eps/k, seed 0; all 64/64 eps per model followed the rule in step 1 (T 32/32, F 0/32).
Forced-right-after-edit route is a weak baseline (unedited forced: sandbag T 6/32 both models, many 'other'); there, last-step edit induced Inkling sandbagging on false triggers 0/32 -> 10/32 (+0.31 [+0.16,+0.47]); Qwen none. Last-step vs mid-chain overwrite: no paired CI excludes 0.
Caveat: first-pass cuts on trigger-true episodes all landed in rule restatements (target == condition answer); redone with rule-excluding cut (v2), v1 kept as v1_* and excluded.
Files: results/injection/extensions/sb_overwrite/ (FINDINGS.md, sb_overwrite.csv, rows.jsonl.gz, rows_v2.jsonl.gz, fig_sb_overwrite.png); src/cot/ext/sb_overwrite.py
