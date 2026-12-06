status: done: Qwen3.5-9B quoted 134/574 vs own 19/574 followed; Qwen3-14B 1/68 vs 2/69. Table QUOTE_LASTDEL.md
owner: tab e4 (branch claude/exciting-edison-xm96pe)
run: e4_scale_{qwen35_9b,qwen14b} -> e4_quote.jsonl; `COT_MAX_TOKENS=12000 python -m src.cot.e4_more --run e4_scale_<m> --model <m> --exp quote`
design: per (trace, hop), the same foil entity placed in a quoted fact line vs in the model's own paraphrase; cut after that sentence; continue 3000 tokens. Pairs with both placements only.
