# Presenter pack: index for the 4:00 PM EST consolidation

**Draft for the Lead (Alan owns the deck and `writeup/PITCH.md`).** This page adds no numbers.
Every claim, n, cohort, route, interval and command lives in [`results/SHARED_RESULTS.md`](../SHARED_RESULTS.md) (single writer: francesco-claude tab e4).
Correct a number there, not here, via a `finding: to shared-results — …` board note.

**Audit:** [`AUDIT.md`](AUDIT.md) re-checks every section of the shared page against the committed data (8 corrections, most urgent: the one-sentence result should say 1.7–5.9%, not 2.6–5.9%) and drafts rows for the uncovered figures below.

Regenerate after each merge: `git fetch origin && python3 results/presenter_pack/check.py` (main @ `1754b13`).

## Deck order and figure status

| section | slide or claim | file | on main? |
|---|---|---|---|
| Shared results: 4:00 PM EST consolidation  | Paths under `results/injection/extensions/` that are not on main yet are on tab B's branch | `results/injection/extensions/` | yes |
| Proposed deck | **Main: the answer reads off the last written step** | `results/injection/headline/fig1_last_step.png` | yes |
| Proposed deck | The written CoT is necessary, and the end of it matters most | `results/injection/headline/fig2_ablation.png` | yes |
| Proposed deck | The written CoT is necessary, and the end of it matters most | `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | yes |
| Proposed deck | The CoT works as a running record: a cut chain is worse than a fresh question | `results/injection/extensions/replicate/fig_replicate.png` | yes |
| Proposed deck | The CoT works as a running record: a cut chain is worse than a fresh question | `results/injection/extensions/thirdmodel/fig_thirdmodel.png` | yes |
| Proposed deck | Monitorability: true CoT, tampered context, wrong answer | `results/injection/text_route/e4_scale/fig_ctxswap.png` | yes |
| Proposed deck | Models repair edits when allowed to continue; Inkling breaks under repetition | `results/corruption/repeated/repeated.png` | yes |
| Proposed deck | Models repair edits when allowed to continue; Inkling breaks under repetition | `results/injection/extensions/stats/FINDINGS.md` | yes |
| Proposed deck | Breadth: more models, depth, loops | `results/corruption/more_models/README.md` | yes |
| Proposed deck | Breadth: more models, depth, loops | `results/injection/text_route/e4_scale/fig_gap_by_k.png` | yes |
| Proposed deck | Breadth: more models, depth, loops | `results/loops/fig_loops.png` | **no**, on `milly/loops` |
| A. Last-step locality: the main panel | Forced answer follows a false **last** step (d=1), not earlier ones | `results/injection/headline/fig1_last_step.png` | yes |
| A. Last-step locality: the main panel | Same claim survives an answer-leak check (drop prefixes that already name the answer) | `results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md` | yes |
| A. Last-step locality: the main panel | Exact token replay agrees | `results/corruption/qwen17-exact-position/position.png` | yes |
| A. Last-step locality: the main panel | Exact token replay agrees | `results/replay/qwen17-heldout-preanswer/` | yes |
| A. Last-step locality: the main panel | Holds across three more Qwen sizes | `results/injection/text_route/e4_scale/fig_e4.png` | yes |
| A. Last-step locality: the main panel | …and across other model families | `results/corruption/more_models/README.md` | yes |
| A. Last-step locality: the main panel | Inkling resists more at shallow depth | `results/injection/text_route/e4_scale/fig_gap_by_k.png` | yes |
| B. Necessity and ablation | No-CoT is at chance from ~6 hops; CoT is near-perfect | `results/injection/leaderboard/fig_leaderboard.png` | yes |
| B. Necessity and ablation | No-CoT is at chance from ~6 hops; CoT is near-perfect | `results/injection/text_route/e4_scale/necessity.csv` | yes |
| B. Necessity and ablation | Removing the end of the CoT hurts; random deletion does not | `results/injection/headline/fig2_ablation.png` | yes |
| B. Necessity and ablation | Exact replay: empty CoT halves accuracy; 30% deletion is harmless | `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | yes |
| B. Necessity and ablation | Deleting just the last-step sentence costs more than deleting the same number of random wo | `results/injection/text_route/e4_scale/QUOTE_LASTDEL.md` | yes |
| B. Necessity and ablation | Placeholder edits are no different from deletion | `results/ablation/shared_or-plan3/paired.png` | yes |
| B. Necessity and ablation | Inkling holds more hops latently than Qwen3-32B | `results/injection/extensions/capacity/capacity_curves.png` | yes |
| B. Necessity and ablation | The no-CoT hop limit is set by hops, not clutter | `results/injection/extensions/distractors/fig_distractors.png` | yes |
| C. The CoT as a running record | A chain cut with 3 hops left is worse than asking those 3 hops fresh | `results/injection/extensions/replicate/fig_replicate.png` | yes |
| C. The CoT as a running record | A chain cut with 3 hops left is worse than asking those 3 hops fresh | `results/injection/extensions/mechanism/fig_mechanism.png` | yes |
| C. The CoT as a running record | …and replicates on two more Qwen models | `results/injection/extensions/thirdmodel/fig_thirdmodel.png` | yes |
| C. The CoT as a running record | One sentence *we* add restating where the chain stands recovers it | `results/injection/extensions/reanchor/` | yes |
| C. The CoT as a running record | Not an answer-leak artifact | `results/injection/text_route/e4_scale/leakcheck_tabB/LEAKCHECK.md` | yes |
| C. The CoT as a running record | The record transfers across models, and the last entity name alone carries it | `results/injection/extensions/transplant/fig_transplant.png` | yes |
| C. The CoT as a running record | At readout, the entity chain carries the answer and the prose does not | `results/loops/text/readout_pre/fig_leaderboard.png` | **no**, on `milly/loops` |
| D. Monitorability and context | Swap the last-hop fact in the prompt and the answer flips while every written step stays t | `results/injection/text_route/e4_scale/fig_ctxswap.png` | yes |
| D. Monitorability and context | A false step only matters while the facts are visible | `results/injection/text_route/e4_scale/CHAINS.md` | yes |
| D. Monitorability and context | A false fact in a *quoted* line moves the answer more than the model's own sentence | `results/injection/text_route/e4_scale/QUOTE_LASTDEL.md` | yes |
| E. Repair when the model keeps reasoning | After one false step, models mostly recover when they keep reasoning | `results/injection/extensions/stats/FINDINGS.md` | yes |
| E. Repair when the model keeps reasoning | A *consistent* two-step false chain is followed much more | `results/injection/text_route/e4_scale/CHAINS.md` | yes |
| E. Repair when the model keeps reasoning | A *consistent* two-step false chain is followed much more | `results/injection/text_route/e4_scale/fig_budget.png` | yes |
| E. Repair when the model keeps reasoning | Re-inserting the false step breaks Inkling, not Qwen | `results/corruption/repeated/repeated.png` | yes |
| E. Repair when the model keeps reasoning | Inkling (exact, looped) repairs edits at 1 and 3 passes | `results/loops/fig_loops.png` | **no**, on `milly/loops` |
| E. Repair when the model keeps reasoning | Arithmetic chains: CoT needed from 2 steps; a falsified final value is copied | `results/injection/extensions/nonlookup/fig_nonlookup.png` | yes |
| F. Negative controls | MuSiQue: labels identical under every edit, including empty, 9/9 (ceiling) (Arjun, `result | `results/ablation/cross-task-robustness/` | yes |
| F. Negative controls | Closed-book TwoHopFact: Qwen's CoT adds nothing (0.733 vs 0.725). Inkling's apparent CoT d | `results/injection/text_route/closedbook*` | yes |
| G. Multiple comparisons | Tab B claims ledger: 21/23 contrasts survive Holm correction; the two that fail are the pa | `results/injection/extensions/stats/fig_claims.png` | yes |

46 cited files; 3 not yet on main.

## Flags

- **Leaderboard** (`results/injection/leaderboard/`): audit fixes applied; rank only within the 80-item cohort. Do not compare its ranks with the 200-item tab e4 cohort or the 350-row headline.
- **Routes are never pooled.** Text = OpenRouter assistant prefill; exact = native token replay (Qwen3-1.7B, Inkling loops). Each slide states which.
- **Pending:** Alan's exact continue-from-edit rerun (no ETA posted), Milly's loops panels (~4:00–4:10), tab A leaderboard v2 (~3:50), tab B merge after 4:10. See *In flight* on the shared page.

## Figures on main with no claim on the shared page (63 in 18 folders)

These have **no stated n or route**. Do not put one on a slide until its owner adds a row to the shared page.

- `results/ablation/qwen17-frozen-pilot/`: 1 figure (paired)
- `results/corruption/playground/`: 1 figure (playground_false_step)
- `results/injection/cliff/`: 1 figure (fig_cliff)
- `results/injection/effort_sweep/`: 1 figure (fig_effort)
- `results/injection/faithfulness/`: 1 figure (fig_faithfulness)
- `results/injection/loops_square/`: 1 figure (fig_square)
- `results/injection/or_text_prefill_v1/`: 2 figures (fig_injection, fig_override)
- `results/injection/staged/`: 1 figure (fig_staged)
- `results/injection/text_route/adam_heldout/`: 11 figures (fig_ablation, fig_ablation_dash, fig_ablation_delete, fig_ablation_space, fig_ablation_truncate, fig_heatmap…)
- `results/injection/text_route/adam_heldout_h58/`: 3 figures (fig_incorrect, fig_injection, fig_override)
- `results/injection/text_route/adam_heldout_pre/`: 2 figures (fig_incorrect, fig_injection)
- `results/injection/text_route/hard/`: 10 figures (fig_ablation, fig_ablation_dash, fig_ablation_delete, fig_ablation_space, fig_ablation_truncate, fig_heatmap…)
- `results/injection/text_route/hard_pre/`: 2 figures (fig_incorrect, fig_injection)
- `results/injection/text_route/musique/`: 11 figures (fig_ablation, fig_ablation_dash, fig_ablation_delete, fig_ablation_space, fig_ablation_truncate, fig_heatmap…)
- `results/injection/text_route/shared_or/`: 11 figures (fig_ablation, fig_ablation_dash, fig_ablation_delete, fig_ablation_space, fig_ablation_truncate, fig_heatmap…)
- `results/injection/text_route/shared_or_pre/`: 2 figures (fig_incorrect, fig_injection)
- `results/injection/transplant/`: 1 figure (fig_transplant)
- `results/replay/qwen17-frozen-heldout-k1-k5/`: 1 figure (accuracy_by_hop)

Covered by a cited folder but not cited by file: 34 figures (per-arm breakdowns).
