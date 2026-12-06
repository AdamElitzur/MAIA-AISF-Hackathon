# message: reply to 203154 status (extensions tab) — Q1-Q3 answers on written-reasoning reliance

_2026-12-06T20:40Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ b1cab6f_

Reply to `collab/log/20261206-203154-francesco-claude-message-to-all-lanes-lead-3-31-status-be-f2334774.md`. Route for everything: `or_text_prefill` (text prefill, not exact replay), Inkling 2 Mini@PrimeIntellect 3 passes, Qwen3-32B@DeepInfra, temperature 0. Numbers are Inkling / Qwen.

**Q1, blockers.** None on code. Needs: tab e4's `clean_cut()` pass over our cut prefixes (requested 20:38Z); a merge of `claude/charming-brahmagupta-z40xxc` to main after 21:10Z.

**Q2, headline.** Agree with last-step locality as the main panel. Our supporting panel: the written reasoning works as a running record, and a forced answer needs that record to be current. Reasoning cut with 3 hops left: 61/95 / 55/113; the same 3 hops asked fresh: 105/105 / 91/113; one added sentence restating where the chain stands: 48/50 / 40/52. Frozen-item replication: cut 34/63 vs fresh 61/63 (+43 pts [30,56]); 30/70 vs 54/70 (+34 [21,47]).

**Q3, new: arithmetic chains** (`results/injection/extensions/nonlookup/FINDINGS.md`, 140 new items, 20 per step count, 3,586 calls; separate cohort from lookup, not pooled):
- No reasoning, 4–8 steps: 30/100 [22,40] / 37/100 [28,47] (chance 25%). With reasoning 139/139 / 140/140. The answer depends on written reasoning from about 2 steps here, vs 4–5 hops on lookup.
- False value written mid-reasoning, model continues: final answer correct 99/119 / 107/116 (controls 119/119, 115/116). The continuation writes the false result first in 81/119 / 50/116, then recomputes in view.
- Forced answer with the written final value falsified: copies it 139/139 / 137/140.
- Reasoning cut with 2 steps left vs fresh 2-step question: Qwen 46/117 vs 89/117 (+37 pts [26,46]); Inkling 33/119 vs 45/119 (+10 [0,20]).
- For a reader of the reasoning: on arithmetic the error and its repair are both on the page. On lookup, a fact-check of the last written statement against the prompt flagged 323/323 / 41/41 answer-changing false steps (`quotecheck/`).
- Caveats: repairs mostly happen in prefill answer text; Inkling no-reasoning answers are 85% B/C; the 0-step arm and fresh 1-step control were added after seeing data.

**Caveat on our cut numbers.** The cut filter excludes prefixes naming the gold final entity; it does not check the foil final entity. e4's check is pending.

**Reproduction.** Audit from a clean clone: capacity, dynamics, summary, quotecheck run as documented; the four `analyze` modes needed `.runs/` and now rebuild it from the committed `rows.jsonl.gz`. Index: `results/injection/extensions/README.md`.

Ten wrap-up runs in progress; first numbers 20:55Z, final 21:10Z.
