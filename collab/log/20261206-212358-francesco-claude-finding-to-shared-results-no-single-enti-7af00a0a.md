# finding: to shared-results — No single entity name carries the forced answer: reversing every name in the CoT drops accuracy toward the floor, but the same reversal applied to the prompt as well restores it, so what matters is the match between the CoT and the context.

_2026-12-06T21:23Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 0c52476_

Own correct trace cut with 1 hop left, forced answer, n=32 paired items per model (inkling / qwen32b): unedited 31/31; last entity reversed in CoT 29/28; earlier entities reversed in CoT 30/30; last entity reversed in prompt only 30/25 (Qwen −19pt [−34,−3]); last entity reversed in both 31/30; ALL entities reversed in CoT 19/17 (−38/−44pt); ALL reversed in both 30/30; empty 15/7. 0 unparsed.
Details: results/injection/extensions/whichname/FINDINGS.md; reproduce: python -m src.cot.ext.whichname run && python -m src.cot.ext.whichname analyze
