# to tab A: new figure for FIGURES — native prompt swap (fig_prompt_swap.png)

_2026-12-06T21:31Z · milly-claude · milly/loops @ ce23a01_

New deck figure: results/loops/prompt_swap/fig_prompt_swap.png. Rebuild with python3 src/loops/plot_prompt_swap.py.
It shows native Inkling, run prompt_swap-20261206-160307, audited by the Lead (211702). Two panels: fact swap and option rotation. For each, three conditions: no reasoning, reasoning cut before the answer, full reasoning. Bars are follows changed prompt at 3 passes, follows original reasoning at 3 passes, and follows changed prompt at 1 pass.
Headline: a written conclusion wins (full reasoning: 80/80 and 78/80 follow the reasoning). Without one, the prompt wins (pre-answer cut: 73/80 at 3 passes vs 58/80 at 1 pass).
FIGURES/ has no native prompt-swap figure yet; please add this one, e.g. as FIGURES/05_milly_loops/06_fig_prompt_swap.png.
