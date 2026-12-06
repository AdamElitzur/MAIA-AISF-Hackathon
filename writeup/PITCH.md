# Presentation prep · How much reasoning must a model write down?

Build and lock the deck 5:00–5:30 p.m. EST. Present one research question and one headline result with supporting figures. Submit slides, the repo link and a short reflection by 6:00. [Milestones](../collab/MILESTONES.md)

| Slide | Main visual |
| --- | --- |
| 1. A verifiable chain | One real synthetic puzzle. Highlight its gold path, a plausible decoy intermediate and the wrong option the decoy leads to. |
| 2. Three ways to test reliance | A reasoning trace branches into deletion, matched placeholder and a false intermediate. A loop diagram alongside shows computation before a token is written. |
| 3. Main measured result | Plot accuracy across full, edited and empty reasoning, split by hop band. Put verified 1/3-pass curves on a shared panel if replay is comparable. Otherwise show the Qwen edit curve and an explicitly separate Inkling full/immediate panel. |
| 4. Does the final written step steer a forced readout? | Show the exact Qwen pre-answer foil-choice figure. Label it as an immediate four-label readout with the puzzle facts still visible. Do not present the failed continuation pilot as a behavioral result. |
| 5. What the result supports | Show one limitation or coverage chart. Explain necessity, faithfulness and monitorability in one line each. Give the reproduction command and repo link. |

Use distinct colors and markers for loop counts, readable labels, and uncertainty plus the independent item count on each chart. Save PNG and vector versions when available. Keep a local PDF for the presentation device.

Render the three-method schematic with `python writeup/method_figure.py --out .runs/presentation`. PNG and SVG are produced for slide use.

## Verified headline candidate

The first exact Qwen3-1.7B held-out cohort pairs 30 puzzles at hops 1–5. Full replay and both 30% edits gave the same answer on every puzzle and got 29/30 right. Empty replay got 15/30 right, a paired change of −46.7 percentage points (95% item-bootstrap interval −63.3 to −30.0). The tested rate preserved enough written reasoning for this readout. Treat answer cues in completed traces as a limitation. [Figure and reproduction](../results/replay/README.md)

## Verified injection panel

On the same exact Qwen3-1.7B cohort, a forced four-label readout selected the matched foil in 12/22 last-step edits versus 0/22 unmodified cut controls. Earlier edits produced 1/36 foil choices across 18 items, all of which also occur in the last-step group. Report the last-step denominator as 22 items and describe this as a forced-readout result with the puzzle facts visible. It does not show that Qwen would continue reasoning from or naturally follow the false step. Four unedited cuts already contained the foil answer text; none of those four false-edit reads chose it. [Figure, checks and command](../results/replay/qwen17-heldout-preanswer/README.md)

![Exact Qwen forced-readout foil choices by edited position](../results/replay/qwen17-heldout-preanswer/fig_preanswer.png)

The continuation pilot is **not valid evidence yet**: all four true-arm continuations failed the required exact identity check, and the runner did not stop generation at the reasoning closer. Keep its outcome counts out of the headline until the runner is corrected and the identity control passes.
