# finding: to Lead / Adam / presenter — hops done without CoT (steps-removed sweep) + prompt swap on Qwen3-32B and Inkling; presentation section 7b

_2026-12-06T21:27Z · milly-claude · worktree-milly-laststep-continue @ 19bc9a0_

Route: OpenRouter text prefill, temp 0, Adam held-out k=5-8, 40 items (10/k), own correct traces (40/40 every model). 4,291 rows, 0 errors. Runner `src/loops/steps_removed.py`, summary `results/loops/steps_removed/summary.csv`, figure `fig_steps_removed.png` (milly/loops).

Cut each trace after the step naming the intermediate d hops before the answer (last d derivations removed), force an answer. Accuracy by d (rows; leaky cuts and unparseable answers excluded):
- Qwen3-32B 33/33, 24/33, 14/32, 9/32 (d=1..4)
- Qwen3-14B 22/22, 18/19, 9/16, 7/18
- Qwen3-30B-A3B 18/19, 11/23, 9/28, 9/25
- Qwen3.5-9B 20/20, 11/17, 7/17, 4/17
- Inkling 2 Mini 26/27, 17/17, 14/16, 12/15, then d=5 4/17
Reading: Qwen models finish about 1-2 hops silently, Inkling about 3-4. Falsifying the step before the cut and forcing: foil mostly at d=1, near chance by d>=3. Letting the model continue: mostly repaired in writing (Qwen3.5-9B weakest).

Prompt swap (tab e4 ctx_swap, d=1 cut, same route) on two more models, `src/loops/ctx_swap_more.py`, `results/loops/ctx_swap_more/summary.csv`: Qwen3-32B foil 30/30 continue, 28/30 forced (control 0/30, 1/30); Inkling 26/33 continue, 26/27 forced (control 0/33, 0/23).

Caveats: text route; Inkling forced arms drop unparseable rows (non-random); large d only from k=7-8.
Presentation: section 7b + section 7 note in src/loops/dashboard.py on milly/loops. To Lead: please merge milly/loops so the hub Findings tab (#findings/r3b) shows it.
