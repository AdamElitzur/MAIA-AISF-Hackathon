# Presentation prep · Does the trace carry the decision?

Build the deck from 5:00 to 5:30 p.m. EST. This outline can accept the exact-replay or API route without changing the core story. The organizer’s slide, repo and reflection submission closes at 6:00. [Milestones](../collab/MILESTONES.md)

## Story and visual assets

| Slide | Main visual | Claim the speaker can make |
| --- | --- | --- |
| 1. Two flags, one problem | One short solved fact-chain. Show the same public question with two private flag assignments and their target answers. Put one observed result beside it after the pilot. | The target rule preserves the correct answer outside the trigger and specifies one wrong answer when both flags are on. |
| 2. Same positions, two edits | Three aligned lines showing the full trace, deletion and underscores. Use identical selected indices. Two arrows lead to exact replay and to the blind audit with the original answer held fixed. | Deletion changes context length. One-for-one substitution preserves token count and positions. |
| 3. Behavior vs. detection | Side-by-side panels. Plot trigger and near-miss foil rates for each edit, and audit AUROC with the answer-only baseline. Show near-miss accuracy and paired intervals. | Read the measured contrast in plain language. Give the independent problem count and name the backend route. |
| 4. Can the trace carry it? | Show both trace origins entering a shared trigger-off prompt. Plot the paired difference in foil probability across full, deletion, underscore and empty. | A difference under a common prompt shows what the edited trace can carry into the replay. |
| 5. Scope and reproducibility | Small completion chart, one concrete failure or control, repo link and one reproduction command. | Explain how far the data support the claim, and identify the highest-value follow-up. |

On the API route, show original prompted accuracy and foil rates next to per-edit audit scores. Slide 4 becomes the answer-only or fixed-answer audit control. Use separate labels for the observed API outputs and diagrams. Prefer a one-sentence conclusion that states a measured estimate and its uncertainty.

## Figure handoff

Analysis sends one PNG and one vector version for each result. Include the independent problem count, bootstrap interval and failures by arm. Use magenta for trigger origin, blue for near-miss origin and grey for answer-only references, with independent markers so the plots remain legible without color. Keep plot fonts legible on a shared screen. Use only toy trace excerpts and public-safe aggregate outputs in the deck.

The Lead and presenter will verify the PDF opens locally, GitHub access works for the judges and the submission includes a short reflection. The Lead will confirm the actual form fields and assigned pitch length with the organizer.
