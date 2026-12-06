status: measured (tab e4), route or_text_prefill (text-conditioned, NOT exact replay)
# The answer is a context lookup on the last written entity: swap that fact and answers move even though the CoT is true
Prefix = model's own true trace cut after the last intermediate (d=1); the facts for the last hop are swapped between the gold and foil chains.
When the prefix doesn't yet name the answer: foil 102/102 continue and 80/102 forced (Qwen3-14B), 139/139 and 94/143 (Qwen3-30B-A3B, complete), 82/83 and 82/83 (Qwen3.5-9B); no-swap control 0-2 foil.
Answer already written: forced keeps it (2/82, 4/29, 0/30 foil). Continue re-checks in Qwen3 (52/82, 45/54 foil; the earlier 22/25 was a partial 30B run) but not in Qwen3.5-9B (2/30).
Command: `python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --variants ctx_swap,true2 --positions last --out-name chains_ctx.jsonl`.

Figure: `results/injection/text_route/e4_scale/fig_ctxswap.png` (`python3 -m src.eval.plot_ctxswap`). Monitorability: the prefix is the model's own unedited CoT (counts keep only prefixes that have not yet written the answer), so a CoT-only monitor sees an ordinary trace while the answer flips to the foil.
