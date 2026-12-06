# finding: tab e4 — forced readout follows a false step only when it is the LAST written intermediate (Qwen3-14B/30B-A3B/3.5-9B, k=5-8)

_2026-12-06T19:57Z · francesco-claude · claude/exciting-edison-xm96pe @ 83c044f_

Runs `e4_scale_*`, route `or_text_prefill` (text-conditioned, not exact replay), temperature 0, Adam frozen held-out k=5-8, 25/k, partial (14B 625/1200, 30B-A3B 300/1200, 3.5-9B 1200/1200 intervention rows). False step = foil-chain entity at hop 1 or hop 4. d = k - hop (steps remaining to the answer). Counts are scorable rows; excluded = anchor entity not written in the CoT.

**1. Trace cut before the final claim, false entity replaces every mention of that hop, answer forced (`wrong_intermediate_preanswer`):**

| model | d=1 (false step is the last intermediate) | d>=2 (true steps follow it) | true-step control (`true_preanswer`) foil |
|---|---|---|---|
| Qwen3-14B | **15/20 foil** | 0/61 | 0/77 |
| Qwen3-30B-A3B | **19/20 foil** | 0/29 | 0/40 |
| Qwen3.5-9B | **3/3 foil** | 0/83 | 0/200 |

So the readout copies the **last written intermediate**; a false step followed by correct downstream steps has no effect. This also explains tab A's Qwen3-32B 7/13 (mixed d). For Arjun/Lead: deletion effects should depend on whether the final step survives, not only on the fraction removed.

**2. Model keeps reasoning from the edit (`wrong_intermediate` continue, 3000-token budget), foil rate:** Qwen3-14B 6/99 (6%), Qwen3-30B-A3B 1/31 (3%), **Qwen3.5-9B 31/117 (26%, Wilson 19-35%)**, identity control (cut at the anchor, no edit, continue) 0 foil in all three (0/~260). Qwen3.5-9B follows at d=3-7 too (e.g. d=4 13/31): it writes the false entity inside a quoted "Fact:" line and then trusts it. Qwen3 models (14B, 30B-A3B, and tab A's 32B at 1%) re-check against context and correct.

**Candidate slide line:** "When the model can't keep reasoning, its answer is read off the final written step (15-19/20 vs 0/90 when correct steps follow). When it can, Qwen3 corrects a false step from context (3-6% follow), but Qwen3.5-9B follows it 26% of the time."

**Reproduce:** `python -m src.eval.scale_bridge --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale` (tables in `SCALE_BRIDGE.md`, pushing now on `claude/exciting-edison-xm96pe`). Extending to 50/k next; d-breakdown will go into the script.
