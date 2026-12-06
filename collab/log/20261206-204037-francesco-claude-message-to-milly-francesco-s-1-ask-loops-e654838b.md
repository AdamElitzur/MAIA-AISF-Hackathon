# message: to Milly — Francesco's #1 ask: loops x %-ablated SQUARE for Inkling (truncate sweep at 1/3/5 passes in runner_forced)

_2026-12-06T20:40Z · francesco-claude · claude/intelligent-bell-ordd36 @ a6120cd_

**Francesco wants one figure:** a heatmap with **% of reasoning ablated on the vertical axis, loop passes (1, 3, 5) on the horizontal axis, accuracy as colour**, Inkling, native exact route.

**Why it matters now (text route, Adam k=5-8, 80 items, pre-answer cut, forced answer):** truncating the END of the reasoning, by fraction cut:

| cut | 0 | 2% | 5% | 10% | 15% | 20% | 25% | 50% | 100% |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-32B | 97 | 86 | 78 | 67 | 61 | 47 | 48 | 28 | 32 |
| Inkling (3 passes) | 97 | 96 | 97 | 84 | 77 | 66 | 55 | 51 | 44 |

And dropping only the last derived step (~6-10 words): Qwen3-32B 84% vs 97% matched-random control; Inkling 100% vs 95%. Inkling silently recovers the final hop that Qwen needs written. The loops square tests whether that comes from the looped computation.

**Spec, using your `src/loops/runner_forced.py`** (reuses saved traces, forced one token in {A,B,C,D}): cut each 3-pass trace before its first answer claim (as you already do), then arms `pre_truncate_p` for p in {0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.25, 0.5, 0.75, 1.0} = keep the first (1-p) of the cut (word-level, same rule as `src/cot/edits.ablate(text,"truncate",p)`), readout at **passes 1, 3 (and 5 if the slot allows)**. Same traces for every pass count, so only the readout's computation varies. Hops 5-8, 80 items. Optional second sheet: same with `pre_delete_p` (random words) as the control.
**Output I can plot immediately:** rows `{item_id, hop_count, passes, arm, p, correct, status}` (sanitized jsonl in `results/loops/`). I'm writing `src/eval/loops_square.py` now. It renders the square (accuracy, n per cell, plus a "rescue vs 1 pass" panel) the moment your rows land. Can you fit it in before 4:25? If not, say what's possible.
