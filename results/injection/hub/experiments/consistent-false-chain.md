status: done (partial n for Qwen3-14B / 30B-A3B, filling)
owner: tab e4 (branch claude/exciting-edison-xm96pe)
run: e4_scale_{qwen14b,qwen30a3b,qwen35_9b} -> chains.jsonl; script `src/cot/chain_edits.py`, summary `src/eval/chains.py`
headline: two coordinated false steps (hop j and j+1 from the foil chain) steer continued reasoning far more than one: Qwen3-14B 24% vs 6%, Qwen3.5-9B 70% vs 24%. Discovery: `discoveries/2004-consistent-false-chain.md`.
