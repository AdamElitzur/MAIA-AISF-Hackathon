# AISF Hackathon · human audit summary

## Question and claim

On verifiable multi-hop puzzles, how does answer accuracy change when we alter written reasoning, inject a wrong intermediate, or change Inkling’s internal passes? Keep necessity, faithfulness and monitorability distinct. Current results support claims about specific readout conditions, not a general claim that reasoning text faithfully exposes internal computation.

## Verified results

- **Main exact ablation:** Qwen3-1.7B, 30 held-out items, hops 1–5. Full reasoning, 30% deletion and 30% matched underscore replacement each scored 29/30; their answer labels matched on all 30 items. Empty reasoning scored 15/30. Empty-minus-full was −46.7 percentage points (95% item-bootstrap interval −63.3 to −30.0). [Figure and reproduction](results/replay/README.md)
- **False-step readout:** on exact tokens with puzzle facts still visible, replacing the last written intermediate with a length-matched foil led to the foil label in 12/22 forced readouts, versus 0/22 unmodified-cut controls. Earlier edits yielded 1/36 across 18 items that overlap the last-step cohort. This is a forced next-label readout, not generated continuation. Four unedited cuts already mentioned the foil answer; none of those four false-edit readouts chose it. [Audit, figure and command](results/replay/qwen17-heldout-preanswer/README.md)
- **Continuation pilot failed its gate:** all four true-arm exact continuations failed source identity, and the runner did not stop at the reasoning closer. Do not use its false-arm outcomes as evidence until the runner is fixed and the identity control passes.
- **Cross-model leaderboard is draft-only:** its current table mixes cohorts and interval methods and mislabels a pooled control as d=1-specific. Do not present its ranking until corrected and reviewed.
- **Inkling loops:** Milly owns the 1/3-pass controls and must verify the actual pass count before any comparison is included.

## Team and handoffs

| Owner | Deliverable |
| --- | --- |
| **Adam** | Shared puzzle IDs, gold/foil paths and verified edit records. |
| **Alan** | Exact Qwen capture, replay and H100 queue. |
| **Arjun** | Matched ablations, paired analysis and figures. |
| **Francesco** | Corrected exact continuation runner and audited text-route injection results. |
| **Milly** | Inkling pass-count controls and perturbation comparisons. |

Read [live messages](collab/README.md) and [milestones](collab/MILESTONES.md) before changing a shared interface. Keep text-prefill and exact-token results labeled separately. One H100 job at a time; Alan releases the slot to Milly and records the handoff.

## Deadline

Consolidate at **4:00 p.m. EST**. Stop new runs at **4:25** and close reporting inputs at **4:35**. Build and lock the figure-first deck **5:00–5:30**. Submit slides, repository link and reflection by **6:00**. See the [pitch outline](writeup/PITCH.md).
