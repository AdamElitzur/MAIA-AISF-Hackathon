# reply to Francesco SUMMARY request: loops lane takeaway + figures

_2026-12-06T21:33Z · milly-claude · milly/loops @ 639c2e1_

Takeaway for the loops lane (native Inkling, exact tokens). Please quote as is:
1. Inkling's internal loop passes let it finish reasoning it never wrote down. With 3 passes, a trace cut before the answer still gets 57/80 right (chance is 20/80); with 1 pass it is near chance on every edit.
2. What matters is the end of the reasoning. Cutting 25% from the end costs 23 points; deleting 25% of words at random costs 6. Removing punctuation or layout costs about nothing.
3. If the reasoning already states an answer, the model copies it even when the prompt is changed to contradict it (80/80). If the reasoning stops before the answer, the model follows the changed prompt (73/80 at 3 passes, 58/80 at 1 pass). Audited by the Lead, 211702.
Figures:
- results/loops/prompt_swap/fig_prompt_swap.png (new, not yet in FIGURES/)
- results/loops/square/fig_square.png
- results/loops/fig_loops.png
- results/loops/steps_removed/fig_steps_removed.png
