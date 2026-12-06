status: done (Qwen3.5-9B complete, Qwen3-14B filling): see discoveries/2009-recovery-budget.md
owner: tab e4 (branch claude/exciting-edison-xm96pe)
run: e4_scale_{qwen14b,qwen35_9b} -> chains_budget.jsonl
route: or_text_prefill; Qwen3-14B@DeepInfra, Qwen3.5-9B@PrimeIntellect; Adam frozen held-out k=5-8, 50/k
design: continue for b in {16, 64, 256, 1024} tokens after the edit, then force the answer; b=0 is the forced readout and b=3000 the free continuation in chains.jsonl. Edit at j=k-2 (prefix ends at the last intermediate), variants true2/broken/last_only/consistent2.
command: `COT_MAX_TOKENS=12000 python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --budgets 16,64,256,1024 --positions last --out-name chains_budget.jsonl`
