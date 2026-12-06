# AISF Hackathon · human audit summary

For the cross-lane evidence map, talking points, and open audit holds, read the [research guide](RESEARCH_GUIDE.md).

## Project question

How much does answer quality depend on the written chain of thought, and when can a wrong written step or changed prompt fact steer the answer? Keep **necessity**, **faithfulness**, and **monitorability** distinct. A result about one answer readout does not establish what the model computed internally.

## Evidence ready to present

- **Exact-token ablation, primary:** Qwen3-1.7B on 30 held-out puzzles (hops 1–5). Full reasoning, 30% deletion, and matched 30% replacement each score 29/30; their answer labels match on all 30. Empty reasoning scores 15/30. Empty-minus-full is −46.7 percentage points (95% item-bootstrap interval −63.3 to −30.0). This shows the tested trace carries useful information; the particular 30% edits do not damage this cohort. [Figure and reproduction](results/replay/README.md)
- **Exact false-step readout:** with facts still visible, a forced four-choice readout selects the foil in 12/22 last-step edits versus 0/22 true controls. Earlier edits yield 1/36 across 18 overlapping items. This is local sensitivity in an immediate readout, not a generated continuation. Four unedited cuts already mentioned the foil answer. [Audit and figure](results/replay/qwen17-heldout-preanswer/README.md)
- **Last-step locality, text-prefill:** after removing prefixes that already reveal the answer, a false final step is followed in 284/329 Qwen3-32B rows (86%, Wilson 82–90) and 84/295 Inkling 2 Mini rows (28%, 24–34). This is forced answer readout with prompt facts visible; parse failures are excluded and the Inkling valid sample is smaller. The exact Qwen3-1.7B route independently gives 12/22 foil choices vs 0/22 true controls. [Leak check](results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md)
- **Inkling internal passes, native exact route:** full reasoning is 118/120 at 1 pass and 120/120 at 3. On the same partial text, a 3-pass reader answers 57/80 correctly while a 1-pass reader answers 31/80; a 1-pass trace read at 3 passes gets 32/80, and at 1 pass 22/80. Continuing after entity masking gives 49/80 at 1 pass vs 80/80 at 3; all 31 one-pass misses hit the token cap, with no wrong answers. One pass is off the post-training distribution. In the 3-pass forced readout, punctuation/layout arms score 55–58/80 around 57/80 identity; sentence order and entities matter more. Results are merged on main. [Native square and reproduction](results/loops/square/README.md)
- **Text-prefill context swap, separate route:** on Qwen3-14B, keep the written reasoning true while swapping the last-hop fact in the prompt. On clean cuts, continuation chooses the resulting foil in 102/102 cases; the unchanged-context control chooses it in 0/102. Forced readout is 80/102 foil for the swap and 0/102 for control; the swap arm has 21 parse failures and 1 other answer. This is text-prefill, not exact-token replay. **Exclude Qwen3-30B-A3B:** the raw summary, README/findings and row-level reconstruction disagree on its context-swap counts. [Protocol and rows](results/injection/text_route/e4_scale/README.md)
- **Text-prefill position check:** at 50% ablation, cutting the end of the trace gives 28% for Qwen3-32B and 51% for Inkling 2 Mini, while random word deletion gives 94% and 95%. These are different 80-item hosted-model runs; parser failures and unequal valid subsets are documented. Treat as a supporting pattern, not a pooled comparison. [Counts and exclusions](results/injection/headline/HEADLINE.md)

## Work still gated

- **Inkling loops:** the 1/3-pass full and continuation controls are complete; 3-pass full CoT is 120/120 vs 118/120 at 1 pass. The 3-pass partial-trace forced readout is available (n=80); continue with care about the one-pass distribution shift. The 1/3/5-pass square has 4,800 valid rows across 60 cells. At three passes, random 25% word deletion scores 52/80 and 25% tail truncation scores 38/80 (paired difference 17.5 points, 95% item bootstrap 6.25 to 28.75).
- **Exact continuation:** Francesco’s runner fixes closure stopping, identity gating and unscored capped rows. The old pilot failed identity and is excluded. The corrected rerun also failed the gate: 0/4 true arms reproduced the source, five of eight arms lacked a natural close, and zero pairs were valid. The GPU is released.
- **Leaderboard:** the 80-item text-prefill tables now have common-cohort joins, but their index is heuristic and providers differ. Present component-specific rates, not a model ranking.

## Team and synchronization

| Owner | Lane |
| --- | --- |
| **Adam** | Frozen puzzle IDs, gold/foil paths and false-step records |
| **Alan** | Exact Qwen capture/replay, Lead integration and GPU queue |
| **Arjun** | Matched ablation masks and paired analysis |
| **Francesco** | Continuation runner and text-route injection |
| **Milly** | Inkling pass-count and perturbation comparisons |

Read [AGENTS.md](AGENTS.md), [live plan](collab/PLAN.md), [milestones](collab/MILESTONES.md), then check the message board with `scripts/collab messages --all`. Check the board for the current reservation on the one-GPU allocation. `.env` is ignored and contains local credentials; never stage or print it.

## Presentation and submission

Build the figure-first deck **5:00–5:30 p.m. EST** and submit slides, repository link and reflection by **6:00**. Use [the shared results page](results/SHARED_RESULTS.md) as the live figure index; label text-prefill and exact-token figures separately. See the [pitch outline](writeup/PITCH.md) and [milestones](collab/MILESTONES.md).
