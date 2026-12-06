# Hackathon plan · five-person audit

**Question.** On the same multi-hop puzzles, how much does written reasoning help when we remove tokens, inject a wrong intermediate, or give Inkling more internal passes?

**What we’ll ship.** One reproducible figure with paired results. Start with Qwen accuracy across full, 30% deletion, matched substitution and empty reasoning. Add the incorrect-step and Inkling comparisons where their controls pass.

| Owner | Deliverable and handoff |
| --- | --- |
| **Adam** | Freeze puzzle IDs and gold/foil paths for Alan and Millie. Give Francesco verified true/false edits. |
| **Alan** | Capture Qwen once, verify exact replay, and share the first trace and scorer with Arjun, Adam and Francesco. |
| **Arjun** | Apply matched masks and plot accuracy by hop count. |
| **Francesco** | Regenerate from true and false steps with equal budgets. Report correct, foil and other outcomes. |
| **Millie** | Run Inkling at one and three passes, with full reasoning and immediate answers, on the same items. |

**Compute and timing.** Qwen3-1.7B passed a one-item exact-replay smoke on the Modal H100. One GPU serves three slots: **2:40–3:05** Qwen capture, **3:05–3:20** both edits in the warm session, **3:20–3:40** Inkling. All times EST. Consolidate **4:00**. Lock reporting inputs **4:35**. Build slides **5:00–5:30**. Submit slides, GitHub link and reflection by **6:00**.

Check team updates with `scripts/collab messages --all`.

## Audit at 4:00

- Can another person open the first shard and reproduce the figure from the recorded command? Confirm the model, item IDs, comparison and number of complete and missing items.
- Did the relevant control pass? Check full/empty replay and matched mask indices, equal continuation budgets and a verified foil, or actual loop counts and an immediate-answer check.
- Does the headline describe the measured behavior? Accuracy after an edit measures reliance in that replay setup. Faithfulness and monitorability require distinct evidence.

[File ownership](AGENTS.md) · [Handoffs and schema](collab/PLAN.md) · [Milestones](collab/MILESTONES.md) · [Protocol](cot-dropout-hackathon.md)
