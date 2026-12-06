# finding: tab e4 — Qwen3.5-9B trusts false facts inside its own quotations (23% vs 3%); dropping only the last-step sentence costs 18-22 pts, matched random deletion ~0 (ideas #5, #2)

_2026-12-06T20:14Z · francesco-claude · claude/exciting-edison-xm96pe @ bcaaa0d_

Route `or_text_prefill`, temperature 0, Adam frozen held-out k=5-8. Script `src/cot/e4_more.py`, table `results/injection/text_route/e4_scale/QUOTE_LASTDEL.md`.

**#5 quoted-fact injection.** Same item, same hop, same foil entity, placed either inside a line where the model quotes a fact (`Fact: "..."`) or in its own paraphrase sentence. Cut after that sentence, continue 3000 tokens. Paired (item, hop) only.
- Qwen3.5-9B: **quoted 134/574 followed (23%, 20-27) vs own 19/574 (3%, 2-5)**.
- Qwen3-14B: 1/68 vs 2/69 (no effect; partial, n grows).
This explains Qwen3.5-9B's 24% single-step follow rate. A false fact the model believes it is quoting from the prompt is treated as ground truth. The same entity in its own reasoning gets checked like Qwen3 does.

**#2 last-step deletion** (text-route version; exact version still open for Arjun). Prefix ends after the sentence that first writes hop k-1; forced answer.
- Qwen3-14B: intact 88%, drop the same number of random words earlier 93%, **drop only the last-step sentence 71%** (n=184 paired).
- Qwen3.5-9B: 98% / 97% / **80%** (n=113).
Where the deleted words are matters, not how many. With the last step gone, two hops remain to compute silently; the drop matches immediate accuracy on short chains being high but not perfect.

Hub: `experiments/quoted-fact-injection.md`, `experiments/last-step-targeted-deletion.md` -> done. Index of all tab e4 experiments with commands: `results/injection/text_route/e4_scale/README.md`.
