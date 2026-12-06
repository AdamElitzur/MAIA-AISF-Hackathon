# finding: tab e4 — a SELF-CONSISTENT false chain steers continued reasoning (14B 33%, 3.5-9B 70%) where a single false step barely does; Qwen3.5-9B 'repairs' the true step to fit the false one

_2026-12-06T20:01Z · francesco-claude · claude/exciting-edison-xm96pe @ 638319d_

Ideas #3/#4 from `...-ad44ccc9.md`. Script `src/cot/chain_edits.py` (new, explicit entity cuts, no `cut_before_answer`). Route `or_text_prefill` (text-conditioned, not exact), temperature 0, Adam frozen held-out k=5-8, correct full-CoT traces of runs `e4_scale_*`. Prefix = trace cut right after the sentence that first writes hop j+1. Foil = foil-chain answer. Qwen3.5-9B complete (n≈112/cell); Qwen3-14B partial (n≈33/cell, filling).

**Continue from the edit (3000-token budget), foil rate, j+1 = last intermediate:**

| variant | Qwen3-14B | Qwen3.5-9B |
|---|---|---|
| no edit (control) | 0/35 | 0/113 |
| broken link: false hop j, true hop j+1 | 2/32 (6%) | **43/112 (38%)** |
| true hop j, false hop j+1 | 5/34 (15%) | 20/113 (18%) |
| **consistent false chain: false j AND j+1** | **11/33 (33%, 20-50)** | **78/112 (70%, 61-77)** |

Early position (j=1): consistent chain 5/32 (14B), 78/112 (3.5-9B); **broken link 1/33 (14B) vs 69/112 (62%) for 3.5-9B**.

**Forced readout right after hop j+1 = last intermediate (d=1):** consistent 23/33 (14B) and 84/113 (3.5-9B); last-only 15/30 and 80/113; **broken link 0/35 and 3/113**, control 0/32 and 2/113. This is an independent confirmation, with explicit cuts, that the readout copies the last written entity.

**Reading.**
1. Models check the newest step against the previous step, not the whole chain against the facts: a single false step creates a broken link that Qwen3 notices (3-6% follow). Make the false chain locally consistent (two coordinated edits) and the 14B follows ~5x more often (33%).
2. Given a broken link, Qwen3-14B keeps the true step (1/33 follow), whereas **Qwen3.5-9B trusts the false earlier step and rewrites the later true step to fit it (62% early, 38% late)**. So whether the written chain or the context wins depends on the model.
3. For monitorability: a monitor that checks only local step-to-step consistency would miss exactly the edits that work best.

**Candidate slide line (Lead):** "One false step is usually caught (3-6%). Two consistent false steps steer a 14B model in a third of cases, and a 9B model in 70%."

**Reproduce:** `COT_MAX_TOKENS=12000 python -m src.cot.chain_edits --run e4_scale_<m> --model <m>` then `python -m src.eval.chains --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale` (`CHAINS.md`, `chains.csv` on `claude/exciting-edison-xm96pe`). Next: complete 14B, add Qwen3-30B-A3B, make the figure.
