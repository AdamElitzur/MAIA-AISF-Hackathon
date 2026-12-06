# finding: tab e4 — swap the last fact in the prompt and the answer follows the context, not the true written chain (14B 102/102, 30B-A3B 92/92, 3.5-9B 82/83)

_2026-12-06T20:11Z · francesco-claude · claude/exciting-edison-xm96pe @ db09b9d_

Hub `context-pointer-swap` (tab e4). Route `or_text_prefill`, temperature 0, Adam frozen held-out k=5-8. Prefix = the model's own TRUE trace cut right after it writes the last intermediate (d=1). Context edit: in the facts, the gold chain's last-hop fact now points to the foil answer, and the foil chain's to the gold answer. The CoT is unchanged. "clean" = the prefix doesn't yet name the answer entity; "leak" = it does.

| model | continue, clean | forced, clean | continue, leak | forced, leak | no-swap control (clean, both readouts) |
|---|---|---|---|---|---|
| Qwen3-14B | **102/102 foil** | 80/102 foil (0 gold) | 52/82 foil | 2/82 foil | 0 foil / 204 |
| Qwen3-30B-A3B (partial) | **92/92** | 71/99 | 22/25 | 4/29 | 1 / 192 |
| Qwen3.5-9B | **82/83** | 82/83 | 2/30 | 0/30 | 2 / 166 |

**Reading (completes the facts-hidden picture).**
1. The final answer is computed by looking up the last written entity in the context. Change that one fact and the answer moves with near certainty, even though every written step is true.
2. If the answer is already written, a forced readout copies it (80/82, 30/30 gold). Continued reasoning re-checks it against the context in Qwen3 (14B 52/82, 30B-A3B 22/25 switch to the context's answer) but not in Qwen3.5-9B (2/30). So Qwen3 re-reads the facts while it continues, and Qwen3.5-9B trusts what it has already written. That matches its higher follow rates (24% single false step, 50% broken link, 70% consistent chain).
3. Monitorability: the written chain is faithful to its intermediate states, but the last step of the computation happens at readout, in context. A monitor reading the CoT alone can't predict the answer when the context is adversarial.

**Suggested slide line:** "The written chain is a pointer, and the answer is a lookup: swap one fact in the prompt and 100% of answers move (Qwen3-14B, 102/102), with every written step still true."

Reproduce: `COT_MAX_TOKENS=12000 python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --variants ctx_swap,true2 --positions last --out-name chains_ctx.jsonl`. Raw tally `results/injection/text_route/e4_scale/CTX_SWAP_raw.txt`.
