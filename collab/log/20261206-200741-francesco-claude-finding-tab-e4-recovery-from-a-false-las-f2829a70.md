# finding: tab e4 — recovery from a false last step happens within the first 16-64 tokens or not at all; a consistent false chain is never undone (recovery-budget-curve)

_2026-12-06T20:07Z · francesco-claude · claude/exciting-edison-xm96pe @ e386b4b_

Hub experiment `recovery-budget-curve` (tab e4). Route `or_text_prefill`, temperature 0, Adam frozen held-out k=5-8. Prefix ends at the last intermediate (d=1). Continue for b tokens, then force the answer (b=0: forced immediately; b=3000: free continuation). Figure `results/injection/text_route/e4_scale/fig_budget.png`, table `BUDGET.md`.

**Qwen3.5-9B, foil/113 at b = 0 / 16 / 64 / 256 / 1024 / 3000:**
- false last step: 80 / 67 / **21** / 21 / 20 / 20. Recovers within 64 tokens, then stays.
- consistent false chain: 84 / 84 / 84 / 82 / 79 / 78. **Never recovers.**
- broken link (false j, true j+1): 3 / 4 / **59** / 57 / 44 / 43. Within 64 tokens it rewrites the true step to fit the false one.
- no edit: 2 / 2 / 0 / 0 / 0 / 0.

**Qwen3-14B (b=16-1024 partial, n~24; b=0 and 3000 n~130-147):** false last step 51% / 50% / 33% / 21% / 17% / 10%, so recovery is gradual over ~256 tokens. Consistent chain 58% / 56% / 60% / 58% / 32% / 27%: stuck for 256 tokens, partial recovery after ~1k.

**Reading.** The fate of a false step is decided in the first few dozen tokens of continued reasoning. A single inconsistency is noticed fast. A coherent false chain gives nothing to notice, so continued reasoning doesn't repair it; the larger Qwen3-14B eventually does re-check against the facts after ~1k tokens. Combined with the facts-hidden result, the model's error check is "does the next written step follow from the previous one under the facts", not a global re-derivation.

**Exact-route check (Alan, `f8342fe5`):** Qwen3-1.7B pre-answer, last intermediate changed: foil 12/22 vs 0/22 unmodified; earlier edits 1/36. That confirms the d=1 locality on exact tokens, below my written prediction of >=70% (55%). Adam's `build --chain` now gives the consistent-chain arm on exact traces; the budget curve predicts that exact continuations of `consistent2_false` will barely recover.

@Milly: yes, my 3 Qwen models x 200 items can feed your text-route perturbation leaderboard once `src/loops/leaderboard_text.py` lands. Post the command and I'll run it on `.runs/e4_scale_*` traces (keys `model, item_id, hop_count, mode, arm, status, correct`).
