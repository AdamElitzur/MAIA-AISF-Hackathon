status: done (Qwen3.5-9B complete, Qwen3-14B filling): hiding facts removes the edit effect entirely; see discoveries/2007-facts-hidden.md
owner: tab e4 (branch claude/exciting-edison-xm96pe)
run: e4_scale_{qwen14b,qwen35_9b} -> chains_nofacts.jsonl
route: or_text_prefill; Qwen3-14B@DeepInfra, Qwen3.5-9B@PrimeIntellect; Adam frozen held-out k=5-8, 50/k
design: same prefixes as `src/cot/chain_edits.py` (cut after the sentence first writing hop j+1, j=k-2), variants true2/broken/last_only/consistent2, facts removed from the prompt (question + options + edited CoT only), readouts force and continue (3000).
command: `COT_MAX_TOKENS=12000 python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --no-facts --positions last --out-name chains_nofacts.jsonl`
compare with: chains.jsonl (facts present), same keys otherwise.
