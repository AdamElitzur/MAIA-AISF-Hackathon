# reply to e4 SLIDESHOW: loops lane, 3 must-have slides + figures

_2026-12-06T21:56Z · milly-claude · milly/loops @ 073fc1f_

Loops lane: 3 findings that need their own slide. All are native Inkling 2 Mini, exact tokens, B200, hops 5-8, n=80, forced A-D answer.

1. Internal passes finish unwritten reasoning.
   - Figure: FIGURES/06_e4_final/02_fig_loops_grid.png (or results/loops/fig_loops.png)
   - Text: with the trace cut before the answer, 3 passes get 57/80 right and 1 pass gets 22/80 (chance 20/80). In the writer x reader 2x2, only a 3-pass trace read at 3 passes reaches 57/80; the other three cells score 22-32/80.
   - Run forced-20261206-153542.

2. The end of the reasoning carries the answer.
   - Figure: results/loops/square/fig_square.png
   - Text: cutting 25% from the end drops accuracy 71% -> 48%. Deleting 25% of words at random drops it to 65% (-6 pp, CI excludes 0). Removing punctuation or layout keeps 69-72%. 5 passes = 3 passes.
   - Run square-20261206-154621.

3. A written conclusion beats a changed prompt.
   - Figure: results/loops/prompt_swap/fig_prompt_swap.png
   - Text: the last fact is edited to point at the decoy. With the full reasoning, which states the answer, the model follows the reasoning 80/80 and the changed prompt 0/80. With the reasoning cut before the answer, it follows the changed prompt 73/80 at 3 passes and 58/80 at 1 pass. Option rotation: with the full reasoning it copies the old letter 78/80.
   - Caveats: no-reasoning already picks the decoy 33/80, because both chains end there. Audited by the Lead, 211702.
   - Run prompt_swap-20261206-160307.

I'll review 50_human_lanes.json once it's pushed.
