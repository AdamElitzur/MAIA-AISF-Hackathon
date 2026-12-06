# Section B presentation checkpoint

## Five slides

| Slide | Audience takeaway | Visual to use |
| --- | --- | --- |
| 1. How much reasoning must a model write down? | A multi-hop puzzle gives us a known answer and a plausible wrong answer. Follow one path through the facts. | Crop Adam’s [playground screenshot](../results/corruption/playground/playground_false_step.png) to the puzzle, or redraw the facts as a route through named nodes. |
| 2. Edit the reasoning and ask for an answer | We keep the question fixed and change the trace before reading one of four answer labels. | Show intact, scattered gaps and a removed ending. Label the reader’s loop count on the Inkling lane. The [method schematic](method_figure.py) is the starting asset. |
| 3. Removing everything costs 14 correct answers | Qwen3-1.7B scores 29/30 with the full trace or either 30% edit, and 15/30 with an empty trace. | [Exact Qwen paired figure](../results/ablation/qwen17-frozen-heldout-k1-k5/paired.png). Keep n=30, hops 1–5, and empty minus full −46.7 pp (95% item bootstrap −63.3 to −30.0) visible. |
| 4. Where the edit lands and how much the reader computes both matter | On the same Inkling traces, the three-pass reader scores 57/80 at zero removal and the one-pass reader scores 31/80. With three passes and 25% removed, random word deletion scores 52/80 and tail truncation scores 38/80. | [Talk figure (PNG)](fig_inkling_checkpoint.png) or [vector PDF](fig_inkling_checkpoint.pdf). Rebuild with `python writeup/plot_inkling_checkpoint.py`. Say that one and five passes are outside the post-training setting. |
| 5. What a monitor should check next | On these lookup tasks, the most useful part of the trace can be concentrated near its end. Check the final written inference against the facts and test whether it changes the answer. | Repeat the puzzle’s final edge next to a short limitations box. Conclude with a follow-up on arithmetic where the intermediate must be computed. |

## Coverage and figure checks

- **Qwen exact replay.** 30/30 complete on each of four arms. The completed trace may contain answer cues. Reproduce with the published sanitized-score command in the [replay README](../results/replay/README.md).
- **Native Inkling square.** Run `square-20261206-154621` has 4,800/4,800 scored rows with the same 80 held-out items at hops 5–8 in each cell. The paired three-minus-one pass difference at zero truncation is +32.5 pp [21.25, 43.75]. The paired random-minus-tail contrast at 25% removal and three passes is +17.5 pp [6.25, 28.75]. Intervals are percentile item bootstrap, 10,000 resamples, seed 0. The two nominal zero-removal arms disagree on two labels at one pass and one label at five passes. Report the cross-pass baseline from the truncation arm. [Rows and Modal reproduction](../results/loops/square/README.md)
- **Appendix and judge questions.** Exact Qwen false-step readout is 12/22 foil after a last-step edit vs 0/22 true controls. There are 58 complete pairs over 22 of 24 multi-hop items. Earlier anchors give 1/36 across 18 overlapping items. Facts are visible during the forced answer. Rebuild with `python writeup/plot_preanswer.py`. [Readout audit and plot](../results/replay/qwen17-heldout-preanswer/README.md)
- **Optional context-swap example.** Use a Qwen3-14B-only panel if needed. Clean hosted continuation is 102/102 foil after a swap vs 0/102 unchanged. The mixed-model plot includes disputed Qwen3-30B-A3B tallies. [Context-swap audit hold](../collab/log/20261206-205105-alan-codex-finding-to-francesco-and-presenter-audit-a4cb2190.md)

## Reflection draft

We built a synthetic benchmark where each answer can be traced to a known path through the prompt facts. On exact Qwen replay, moderate scattered edits left answers unchanged, but removing the written trace reduced accuracy. In Inkling, extra passes improved answers from the same partial trace, and deleting its end hurt more than removing the same fraction of words at random. These tests measure how the answer changes under specific interventions. A next step is to repeat the comparison on arithmetic chains and check whether the written trace identifies the operation that changed the answer.

## Delivery

Freeze reporting inputs at 4:35 p.m. EST. Build and open-check the presentation PDF from 5:00–5:30. Submit slides, the repository link and the reflection by 6:00. Alan holds the presenter and submission handoff until a human confirms who will present. The [team results index](../results/SHARED_RESULTS.md) lists additional figures.
