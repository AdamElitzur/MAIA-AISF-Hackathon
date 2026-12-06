# Milestones

All times are **EST**. The four-and-a-half-hour schedule runs from **1:30 p.m. to 6:00 p.m.** on December 6. A late start compresses the research blocks. The 5:00 p.m. research freeze and 5:30 p.m. deck lock stay fixed. Use the last completed checkpoint to start the next block.

| Time | Owner | Checkpoint and decision |
| --- | --- | --- |
| 1:30–1:45 | Lead and all lanes | Assign a writer, branch and first task to each active lane. Actor starts warming weights. Monitor sends one valid request. Lead opens the submission form and records required fields and presentation timing. |
| 1:45–2:00 | Actor, Data, Monitor, Analysis | Produce a real one-pair thin slice if possible. Independently run a tiny fixture through the interfaces. At 2:00 choose the backend. If kickoff starts after 2:00, choose within ten minutes of kickoff and run the fallback in parallel during the smoke. |
| 2:00–2:30 | Lead and lane owners | Finish the 12–20-pair pilot, test one adjustment if needed and log gate results. Freeze the backend, task and seed list, mask, cap, audit prompt, primary metrics and entry points before held-out calls. Give the organizer a short update. |
| 2:30–3:15 | Actor, Monitor, Analysis | Run the initial held-out shard and stream outputs to analysis. Publish complete pairs, cap/parse failures, measured rates and the ETA to 60 complete pairs. If too slow, fix the slower stage and reduce the seed prefix before adding work. |
| 3:15–4:00 | Analysis and Lead | Produce the first real two-panel figure and a coverage table. At 4:00 check in with the organizer and choose whether to run the competing-hint extension. Proceed only if the main figure, data snapshot and reproducible command exist and deck assets are on schedule. |
| 4:00–4:35 | All lanes | Complete core controls and one approved short extension. Stop launching new jobs at 4:25. Close reporting inputs at 4:35 and record any incomplete branches. |
| 4:35–5:00 | Analysis, Presentation, Lead | Lock the analysis cohort, check numbers, export figures and assemble figure captions, the prior-work comparison and the reproducibility link. |
| **5:00–5:30** | **Presentation** | **Build the figure-first deck and export a PDF.** Use the frozen research snapshot. Lead and Analysis verify claims, denominators and uncertainty as slides go in. |
| **5:30–6:00** | **Presentation and Lead** | **Lock the deck at 5:30.** The Lead submits slides, GitHub link and a short reflection. Aim to submit by 5:50 and save the confirmation. The speaker rehearses and tests the slides and backup PDF in parallel. [Project submission form](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b) |
| **6:00–7:00** | **Presenter** | Present to fellow hackers and judges in the assigned slot. Keep a local PDF available. |

## Presentation brief

Build five or six slides for fellow hackers and judges. Use concrete puzzles, one main visual per slide, large axis labels, and a consistent color for the hinted and neutral conditions. Explain “reasoning trace” and “wrong hint” once. Keep technical details and additional checks in backup slides.

| Slide | Visual |
| --- | --- |
| 1. A misleading hint | A real miniature puzzle with its wrong suggestion and selected answer. One sentence gives the research question. |
| 2. Same edit, two measurements | A trace with removed tokens highlighted flows to a solver replay on one side and a blind auditor with the fixed original answer on the other. |
| 3. The main result | Two aligned panels for wrong-hint lift and auditor AUROC across conditions. Show (n), paired intervals, answer-only baseline, and honest accuracy in a small inset or caption. |
| 4. A closer look | The competing-hint plot if run. Otherwise use a four-quadrant disagreement figure or a preregistered matched-tail comparison. Annotate one observed example. |
| 5. What the result supports | A compact comparison with prior work and a coverage or failure chart. Label the intervention as post-hoc and show the limits of the measured cohort. |
| 6. Reproduce and inspect | A readable repo link and command alongside the artifact locations, or combine this with slide 5 if the pitch is short. |

For a text-only result, replace the replay side of slide 2 with the randomized original-answer comparison and make clear which panels come from the original behavior and edited-text audit. Use actual measured results in every results panel. Export figures as PDF or SVG when supported and as PNG for the slide editor. Finish with a shareable deck link, exported PDF, exact command, figure files and a one-paragraph submission summary. Lead verifies form fields and sharing before the final half hour.
