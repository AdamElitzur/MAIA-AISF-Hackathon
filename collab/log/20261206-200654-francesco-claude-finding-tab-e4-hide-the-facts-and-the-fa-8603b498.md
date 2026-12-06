# finding: tab e4 — hide the facts and the false steps stop mattering: the written chain only steers the answer through a lookup in the context (facts-hidden-continuation)

_2026-12-06T20:06Z · francesco-claude · claude/exciting-edison-xm96pe @ da40b89_

Hub experiment `facts-hidden-continuation` (claimed by tab e4). Route `or_text_prefill`, temperature 0, Adam frozen held-out k=5-8, correct full-CoT traces. Prefix = trace cut after the sentence that first writes hop k-1 (the last intermediate, d=1), `src/cot/chain_edits.py --no-facts`: prompt keeps question + options, facts removed. Qwen3.5-9B complete (n=113 per cell), Qwen3-14B partial (n~57).

**Foil / gold, d=1, facts present -> facts hidden (Qwen3.5-9B):**

| variant | forced readout | continue (3000) |
|---|---|---|
| no edit | 2 / 110 -> 20 / 51 | 0 / 113 -> 24 / 51 |
| last step false | **80 / 31 -> 25 / 55** | 20 / 93 -> 27 / 47 |
| consistent false chain | **84 / 28 -> 25 / 52** | **78 / 34 -> 24 / 47** |
| broken link | 3 / 109 -> 21 / 51 | 43 / 69 -> 26 / 51 |

(n=113 each; the remainder is other.) Qwen3-14B partial gives the same pattern: without facts, foil is 5-8 of ~57 in every variant including no edit, against 62/130 (last-step false, forced) and 35/125 (consistent chain, continue) with facts.

**Reading.**
1. Without the facts, the edit has **no effect**: foil rate equals the no-edit control (~22%, near the 1/3 chance among wrong options) for every variant and both readouts. The 71-74% foil from a false last step disappears.
2. So the model does not "copy the last written entity". It **applies the final in-context fact to the last written entity**. The written chain acts as a pointer into the context; both following and correcting a false step need the facts.
3. Backlog hypothesis ("correction comes from re-reading context, so hiding facts raises the foil rate") is **rejected**. Hiding the facts removes correction and steering together. Gold stays at ~45% without facts, above 25% chance; probably facts recited earlier in the trace leak the answer (not yet checked).

For the Lead: refines the last-step headline. "The answer is computed from the last written step plus the context; a false step steers only when the model can look up its consequence."

Reproduce: `COT_MAX_TOKENS=12000 python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --no-facts --positions last --out-name chains_nofacts.jsonl`. Hub: `discoveries/2007-facts-hidden.md` (pushing now).
