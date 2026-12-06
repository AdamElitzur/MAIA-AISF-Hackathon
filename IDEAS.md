# Follow-up ideas

Start with the three-track protocol. At 4:00 p.m. EST pick one extension based on the first complete figure. For a new idea record the condition that makes it worth doing, the expected contrast, the owner and a reproducible command.

| When it earns a slot | Idea | Smallest useful comparison |
| --- | --- | --- |
| Full and empty have a usable gap | **Remove the conclusion first.** Check whether a completed trace merely hands the model its own final answer. | Freeze an early prefix cutoff on pilot, then compare fixed-budget prefix replay with the full and empty views. Inspect early answer mentions. |
| Incorrect-step injection has clean anchors | **Compare early and late errors.** Test whether the model follows a false intermediate more readily after it has already solved most of the task. | Take two valid anchors from the same trace and give both branches matched budgets. Report gold, intended foil and other separately. |
| The placeholder effect is large | **Swap the placeholder.** Separate length preservation from a specific underscore or dash artifact. | Reuse the exact mask indices, replace with a different one-token placeholder, and compare with deletion. |
| Inkling passes 1 and 3 run on schedule | **Add pass 5 or replay a common source trace.** Probe whether results depend on the generated trace or on compute at readout. | For pass 5 reuse the same held-out items. For crossover reuse one exact source trace at both established pass counts. Keep the 3-pass post-training distribution as the reference. |
| Stable loop runner exists and the experiment can observe visits | **Edit a single loop visit.** Test a specific signal delivered from one pass to the next. | Use an activation or message hook with an identity replay and pass-matched control. Shared weight edits affect multiple visits, so a visit-specific intervention needs an explicit hook. |
| A verified core result leaves time | **Reverse step order or repeat a false intermediate.** | First test a single order reversal without changing the step text, or a single repeated override with the same continuation budget. Treat controls and multiple interventions as separate runs. |
| Later | **Test monitoring or underperformance on an existing model.** | Apply the same verified replay to an existing sandbagging model or run an independent observer on intermediate-entity recovery. Keep audit outcomes separate from task accuracy and prioritize a released model before new training. |

The earlier prompted flag pilot reached 0.799 answer-only AUROC. If we return to that benchmark, prioritize trace-only and fixed-answer controls before adding more edit rates.

[Main protocol](cot-dropout-hackathon.md) · [Milestones](collab/MILESTONES.md)
