# Presentation prep · How much reasoning must a model write down?

Build and lock the deck 5:00–5:30 p.m. EST. Present one research question and one headline result with supporting figures. Submit slides, the repo link and a short reflection by 6:00. [Milestones](../collab/MILESTONES.md)

| Slide | Main visual |
| --- | --- |
| 1. A verifiable chain | One real synthetic puzzle. Highlight its gold path, a plausible decoy intermediate and the wrong option the decoy leads to. |
| 2. Three ways to test reliance | A reasoning trace branches into deletion, matched placeholder and a false intermediate. A loop diagram alongside shows computation before a token is written. |
| 3. Main measured result | Plot accuracy across full, edited and empty reasoning, split by hop band. Put verified 1/3-pass curves on a shared panel if replay is comparable. Otherwise show the Qwen edit curve and an explicitly separate Inkling full/immediate panel. |
| 4. Does the model follow the false step? | Show paired true and false continuations with gold, foil and other outcome rates. Annotate one verified example and distinguish observed repair from getting the final answer right. |
| 5. What the result supports | Show one limitation or coverage chart. Explain necessity, faithfulness and monitorability in one line each. Give the reproduction command and repo link. |

Use distinct colors and markers for loop counts, readable labels, and uncertainty plus the independent item count on each chart. Save PNG and vector versions when available. Keep a local PDF for the presentation device.

Render the three-method schematic with `python writeup/method_figure.py --out .runs/presentation`. PNG and SVG are produced for slide use.

## Verified headline candidate

The first exact Qwen3-1.7B held-out cohort pairs 30 puzzles at hops 1–5. Full replay and both 30% edits gave the same answer on every puzzle and got 29/30 right. Empty replay got 15/30 right, a paired change of −46.7 percentage points (95% item-bootstrap interval −63.3 to −30.0). The tested rate preserved enough written reasoning for this readout. Treat answer cues in completed traces as a limitation. [Figure and reproduction](../results/replay/README.md)
