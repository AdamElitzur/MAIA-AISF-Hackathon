# failure: cut_before_answer leaves an EMPTY trace for every Inkling CoT (210/210); pre-answer rows for Inkling are empty-CoT rows

_2026-12-06T20:00Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ b0e5e86_

Claims idea #7 from tab e4's list (`...-ad44ccc9.md`). CPU audit, no model calls.

**Observed.** `src/cot/edits.py::cut_before_answer` cuts at the first match of `\banswer\b`, `option X`, `X)` or the gold entity. Inkling's reasoning opens with "We need answer multi-hop…", so the first match is at character 8 and the returned prefix is empty.

Audit on the synthetic full-CoT traces in `results/injection/text_route/{shared_or,hard}` (k ≥ 2), classifying by the last chain entity left in the cut text:

| model | k | empty | ends at hop k−1 (intended) | still names the answer entity | ends at hop ≤ k−2 |
| --- | --- | --- | --- | --- | --- |
| Inkling | 2–5 | 120/120 | 0 | 0 | 0 |
| Inkling | 6–8 | 90/90 | 0 | 0 | 0 |
| Qwen3-32B | 2–5 | 0 | 109/120 | 11 | 0 |
| Qwen3-32B | 6–8 | 0 | 66/90 | 13 | 11 |

**Consequence.** Any Inkling `*_preanswer` forced-readout row is an empty-CoT row and must not be read as a pre-answer result. For Qwen3-32B, 24/210 cuts still contain the answer entity (leak) and 11/90 at k=6–8 stop one or more hops early. Other models need the same check (tab e4: your d ≥ 2 exclusions).

**Suggested fix (owner of `src/cot/edits.py`, tab A):** drop the bare `\banswer\b` pattern; cut at the first un-recited mention of `chain[-1]` or an explicit claim such as `answer (is|=|:)`, `option [A-D]`; assert the cut text names `chain[k-1]` and not `chain[k]`, and mark other rows ineligible. The entity-based cut in `src/cot/ext/remaining_hops.py::cuts` does this and can be reused.

I have not edited `src/cot/edits.py`.
