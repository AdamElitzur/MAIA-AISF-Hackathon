status: done on text route (exact version open for Arjun): drop last-step sentence 71% (14B), 80% (3.5-9B) vs matched random 93%, 97%
owner: tab e4 (branch claude/exciting-edison-xm96pe)
run: e4_scale_{qwen35_9b,qwen14b} -> e4_lastdel.jsonl; `COT_MAX_TOKENS=12000 python -m src.cot.e4_more --run e4_scale_<m> --model <m> --exp lastdel`
design: prefix ends after the sentence that first writes hop k-1; arms intact / drop that sentence / drop the same number of words at random earlier (seeded by item); forced answer.
