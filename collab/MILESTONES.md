# Milestones

All times are **EST** on December 6. Keep the presentation and submission times fixed.

| Time | Owner | Checkpoint and decision |
| --- | --- | --- |
| Now–2:40 | All five, Lead | Pull and read the assignments. Adam freezes the first item IDs and verifies one gold/foil path. Alan gets one Qwen full/empty trace. Arjun and Francesco use the CPU fixture. Milly reports Inkling CPU staging. |
| 2:40–3:05 | Alan owns the H100, Adam checks anchors | Capture one shared Qwen pilot and the first held-out shard. Publish the first complete item and replay manifest immediately, then continue capture. Arjun constructs matched masks and Adam publishes true/false edit records as the first traces land. |
| 3:05–3:20 | Arjun and Francesco with Alan’s warm Qwen runner | Score the first small ablation and false-step batches. Run through the same warm model in the GPU queue. Verify a reproducible contrast and its denominator before scaling. If one input is late, run the ready batch first. |
| 3:20–3:40 | Milly owns the H100 | Smoke 1/3-pass immediate/full controls. At 3:30, release the slot to Qwen if the first valid loop comparison has no viable ETA. Keep any valid intermediate result and record failures. |
| 3:40–4:00 | All five | Finish figures from existing data, verify coverage, and pass the command and artifact path to the Lead. |
| **4:00** | **Lead and all five** | **Consolidate.** Choose only results with checked joins, denominators and controls. Assign one presenter and give the organizer the result sentence. The current exact continuation pilot fails identity (0/4) and the mixed-cohort leaderboard is draft-only until corrected. |
| 4:00–4:35 | Named result owners | Complete selected runs and error checks. Stop launching new jobs at 4:25. Freeze the result cohort and report incomplete rows or variants by 4:35. |
| 4:35–5:00 | Result owners and Presenter | Export figures, label denominators and intervals, verify commands and prepare a short reflection. |
| **5:00–5:30** | **Presentation** | **Build and lock the figure-first deck.** Show a puzzle, a trace edit diagram, the main measured figure and one supporting contrast. Export a PDF. [Pitch outline](../writeup/PITCH.md) |
| **5:30–6:00** | **Lead and Presenter** | Rehearse while the Lead submits slides, GitHub link and reflection. Aim for 5:50 and save confirmation. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b) |
| **6:00–7:00** | **Presenter** | Present in the assigned slot with a local PDF backup. |

One Modal H100 is available and has passed a Qwen3-1.7B exact-replay smoke. CPU preflight and the laptop run independently. Reserve with the Lead and record the command, expected finish and artifact path. Alan releases the warm Qwen slot to Milly explicitly. Use the last verified shard at the reporting cutoff.
