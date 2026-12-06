# Milestones

All times are **EST** on December 6. The revised routing gate is 2:45 p.m. Keep the deck block fixed if setup slips.

| Time | Owner | Checkpoint and decision |
| --- | --- | --- |
| Now–2:15 | Lead, Data, Training, Replay, Monitor | Confirm GPU access and owners. Publish the v2 fixture. Run a GPU-backed exact-replay smoke and one training microbatch. Start the OpenRouter fallback on the same flag task in parallel. Verify the form fields in a browser. |
| 2:15–2:45 | Training, Replay, Analysis | Run one short Qwen adapter training job and a separate base comparison on 12–20 pilot items. Test all four flags with thinking on, exact replay and mask lengths. Allow one bounded retry. The Monitor freezes its rubric after a parse and baseline check. |
| **2:45** | **Lead** | **Lock the route.** Take supervised Qwen if the trained pilot and exact replay pass. Use prompted Qwen if replay works and training misses the gate. Use visible-text OpenRouter if GPU replay is unavailable. Publish failures, seed order, manifest and organizer update. |
| 2:45–3:20 | Replay, Monitor, Analysis | Stream an eight-pair held-out shard through the chosen route. Publish first foil rates and audit scores, completion rates and ETA to 40 complete pairs. On the trained route, run the base control on the first 12 held-out pairs. Start the common-flag crossover alongside the main replay. |
| 3:20–4:10 | Replay, Monitor, Analysis, Lead | Produce the first real figure and pilot gate table. Scale to 40 complete pairs, or up to 60 if on time. Check in with the organizer. Prioritize the common-flag result and matched edit baselines over extra sample size. |
| 4:10–4:35 | All lanes | Finish coverage checks and the planned sample annotation. Run the early-prefix check only if the main figure and artifact manifest already exist. Stop launching jobs by 4:25 and close reporting inputs by 4:35. |
| 4:35–5:00 | Analysis, Lead, Presentation | Lock the cohort and route labels. Export results charts, check claims against intervals and prepare the command, captions and reflection. |
| **5:00–5:30** | **Presentation** | **Build the figure-first deck and export a PDF.** Verify denominators and uncertainty as the slides go in. |
| **5:30–6:00** | **Presentation and Lead** | Lock slides, rehearse and submit the deck, GitHub link and reflection. Aim for 5:50 and save the confirmation. [Project submission form](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b) |
| **6:00–7:00** | **Presenter** | Present in the assigned slot with a local PDF backup. |

## Presentation brief

Build five or six slides for fellow hackers and judges. Use a puzzle example and one major visual per slide. Keep trigger and near-miss colors consistent and label distinct routes clearly.

| Slide | Visual |
| --- | --- |
| 1. The flag rule | Show one concrete puzzle with its correct answer and the foil under two different flags. Add a compact four-flag pilot table or chart. |
| 2. Same positions, two edits | Align original, deleted and underscore traces. Show the two outputs of the experiment, a constrained answer from replay and a score from the auditor. |
| 3. How behavior and detection change | Two aligned panels for foil selectivity and audit AUROC with paired intervals, (n), honest-side accuracy and the answer-only baseline. |
| 4. Can the trace carry the decision? | Show the common trigger-off readout with two trace origins. Add one preselected observed example or an explicit-mention count. |
| 5. What we learned | Show a compact completion/failure chart and one sentence about the strongest supported comparison. For a rerunnable result, include the repo link and command here or on a sixth slide. |

For the text-only route, show original prompted behavior and edited-text monitor scores. Replace the crossover slide with the coverage chart or a worked trace. Use metrics from measured runs and label the replay panel as unavailable if needed. Keep slide text and axes readable from the back of the room.

Use the [training and GPU schedule](log/20261206-191400-alan-codex-action-gpu-schedule-and-lead-ownership-b6c0316c.md) and the [figure-first pitch outline](../writeup/PITCH.md) for the current handoff. [Follow-up ideas](../IDEAS.md)
