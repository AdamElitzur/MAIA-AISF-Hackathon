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

## Cross-model continuation with ablation

**Question.** If one model writes a partial trace, can another continue from it under a tight reasoning budget after parts of the trace are removed? Existing [cross-model transplants](results/injection/transplant/TRANSPLANT.md) force an immediate answer; the [cut-and-continue study](results/injection/extensions/cutcontinue/FINDINGS.md) continues the same model's trace. Their combination is the proposed new comparison.

**Small pilot.** Freeze a matched set of held-out puzzles with genuine clean cuts and no downstream answer entity. Let Inkling write and Qwen3-32B read. Compare intact foreign prefix, a fixed 25% tail cut, same-count random deletion, and an empty prefix. Give each condition 0 and 64 new reasoning tokens, then use the same forced answer readout. Include a one-hop-left foreign cut and a writer-matched Qwen cut if the same items support them. Use identical items, prompt facts, tokenizer-aware edit boundaries and answer scoring across arms. A preliminary offline screen of the published replication traces found 52 candidate items where both writers have one- and three-hop cuts; verify ordering and gold/foil option leakage before freezing IDs.

**Decision and limitations.** Primary paired comparisons are intact vs each edited prefix at a fixed budget, and the change from 0 to 64 tokens relative to the empty-prefix control. Report observed continuation tokens, finish reasons, completions, parse failures and item-bootstrap intervals. The current hosted continuation wrapper drops usage and finish metadata, so it needs instrumentation before this experiment. Verify the provider honors assistant prefill and an actual generation-token cap; ask whether the reader restarts from the prompt or uses the carried state, and inspect continuations before attributing a mechanism. Start on a small complete intersection and use only if the generation route passes controls. This is a follow-up proposal; the current 4:25 run cutoff and 4:35 reporting lock remain in force.

The earlier prompted flag pilot reached 0.799 answer-only AUROC. If we return to that benchmark, prioritize trace-only and fixed-answer controls before adding more edit rates.

[Main protocol](cot-dropout-hackathon.md) · [Milestones](collab/MILESTONES.md)
