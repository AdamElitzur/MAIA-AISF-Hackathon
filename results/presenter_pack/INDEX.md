# Presenter pack: index for the 4:00 PM EST consolidation

**Draft for the Lead (Alan owns the deck and `writeup/PITCH.md`).** This page adds no numbers.
Every claim, n, cohort, route, interval and command lives in [`results/SHARED_RESULTS.md`](../SHARED_RESULTS.md) (single writer: francesco-claude tab e4).
Correct a number there, not here, via a `finding: to shared-results — …` board note.

**Audit:** [`AUDIT.md`](AUDIT.md) re-checks every section of the shared page against the committed data (8 corrections, most urgent: the one-sentence result should say 1.7–5.9%, not 2.6–5.9%) and drafts rows for the uncovered figures below.

Regenerate after each merge: `git fetch origin && python3 results/presenter_pack/check.py` (source: `origin/claude/exciting-edison-xm96pe` @ `2bf2795`).

## Deck plan v2: slide figures

Order and takeaways come from *Deck plan v2* on the shared page (Alan, as Lead and presenter, has final say). The *Do not show* list there is excluded here.

| slide | takeaway | file | on main? |
|---|---|---|---|
| 1 | A puzzle with a known path: we edit the trace, then read one answer letter | `results/corruption/playground/playground_false_step.png` | yes |
| 2 | The written trace is needed: empty trace 15/30 vs full 29/30 (exact Qwen3-1.7B, −46.7 pp [−63, −30]); text rou | `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | yes |
| 3 | **The answer lives at the end**: a 25% block cut from the end drops accuracy to ~50%, the same block anywhere  | `writeup/fig_inkling_checkpoint.png` | **no**, on `adam/data` |
|  |  | `results/injection/surge/block_position/block_position.png` | yes |
|  |  | `results/injection/cliff/fig_cliff.png` | yes |
| 4 | **Falsify the last written step and the answer follows it; earlier steps do nothing.** Same text, 9 readers: 8 | `results/injection/headline/fig1_last_step.png` | yes |
|  |  | `results/injection/deck/fig_false_last_step.png` | yes |
| 5 | Monitorability: true written steps, tampered context, wrong answer. A fact-checking monitor catches 84% of fal | `results/injection/text_route/e4_scale/fig_ctxswap.png` | yes |
| 6 | Given room, models repair their *own* false step out loud (0 silent / 2,868), mostly because the answer was al | `results/injection/extensions/figpack/fig3_false_statements.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
|  |  | `results/injection/extensions/coherentchain/fig_coherentchain.png` | yes |
|  |  | `results/corruption/repeated/repeated.png` | yes |
| 7 | The trace is a running record: a cut chain is worse than a fresh question on 7 models (+27 to +55 pp); loops l | `results/injection/extensions/figpack/fig1_cut_vs_fresh.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| backup |  | `results/injection/text_route/e4_scale/fig_gap_by_k.png` | yes |
|  |  | `results/injection/extensions/figpack/fig2_hops_needed.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
|  |  | `results/injection/extensions/capacity/capacity_curves.png` | yes |
|  |  | `results/injection/leaderboard/fig_leaderboard.png` | yes |
|  |  | `results/injection/extensions/figpack/fig4_summary.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
|  |  | `results/injection/extensions/stats/fig_claims.png` | yes |

## Every cited figure, by section (with n, cohort and route on the shared page)

| section | claim | file | on main? |
|---|---|---|---|
| Key idea: the final written step carries t | 2. **Truncating the end of the CoT is a cliff; random deletion is not** | `results/injection/cliff/fig_cliff.png` | yes |
| Key idea: the final written step carries t | 5. **Swap the context fact behind the last step and the answer flips while the written steps are the model's own, unedited** | `results/injection/text_route/e4_scale/fig_ctxswap.png` | yes |
| Key idea: the final written step carries t | 7. **In computation chains only the last written value is read** | `results/injection/extensions/arithlocal/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| Key idea: the final written step carries t | **Limits.** Inkling resists more on its own short chains (28% pooled over 1–8 hops), but r | `results/corruption/same_text/` | yes |
| How this page works | Last update: 21:00 UTC; presenter-pack audit corrections (11ee630d) applied; tab B correct | `results/injection/INDEX.md` | yes |
| How this page works | Paths under `results/injection/extensions/` that are not on main yet are on tab B's branch | `results/injection/extensions/` | yes |
| A. Last-step locality: the main panel | Forced answer follows a false **last** step (d=1), not earlier ones | `results/injection/headline/fig1_last_step.png` | yes |
| A. Last-step locality: the main panel | Same claim survives an answer-leak check (drop prefixes that already name the answer) | `results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md` | yes |
| A. Last-step locality: the main panel | **Same text, 9 readers: Inkling's resistance is in the text it writes, not in Inkling as a | `results/corruption/same_text/` | yes |
| A. Last-step locality: the main panel | Exact token replay agrees | `results/corruption/qwen17-exact-position/position.png` | yes |
| A. Last-step locality: the main panel | Exact token replay agrees | `results/replay/qwen17-heldout-preanswer/` | yes |
| A. Last-step locality: the main panel | Holds across three more Qwen sizes | `results/injection/text_route/e4_scale/fig_e4.png` | yes |
| A. Last-step locality: the main panel | …and across other model families | `results/corruption/more_models/README.md` | yes |
| A. Last-step locality: the main panel | Leaderboard d=1 follow gap (false-step follow − true-step control), all leak-filtered | `results/injection/leaderboard/LEADERBOARD.md` | yes |
| A. Last-step locality: the main panel | Inkling's resistance lives in its own text | `results/injection/transplant/fig_transplant.png` | yes |
| A. Last-step locality: the main panel | Inkling's resistance lives in its own text | `results/injection/transplant/TRANSPLANT.md` | yes |
| A. Last-step locality: the main panel | Inkling resists more at shallow depth | `results/injection/text_route/e4_scale/fig_gap_by_k.png` | yes |
| B. Necessity and ablation | No-CoT is at chance from 6 hops (Qwen) to 7 hops (Inkling); CoT is near-perfect | `results/injection/leaderboard/fig_leaderboard.png` | yes |
| B. Necessity and ablation | No-CoT is at chance from 6 hops (Qwen) to 7 hops (Inkling); CoT is near-perfect | `results/injection/text_route/e4_scale/necessity.csv` | yes |
| B. Necessity and ablation | Removing the end of the CoT hurts; random deletion does not | `results/injection/headline/fig2_ablation.png` | yes |
| B. Necessity and ablation | Exact replay: empty CoT halves accuracy; 30% deletion is harmless | `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | yes |
| B. Necessity and ablation | Fine truncation cliff: the last few percent of the CoT carry the answer | `results/injection/cliff/fig_cliff.png` | yes |
| B. Necessity and ablation | The cliff holds on a fourth model | `results/injection/surge/` | yes |
| B. Necessity and ablation | It is the position, not the amount: delete a 25% block | `results/injection/surge/block_position/block_position.png` | yes |
| B. Necessity and ablation | Exact Inkling, loops × ablation square: truncation hurts, random deletion does not, and on | `results/loops/square/fig_square.png` | yes |
| B. Necessity and ablation | Exact Inkling, loops × ablation square: truncation hurts, random deletion does not, and on | `writeup/fig_inkling_checkpoint.png` | **no**, on `adam/data` |
| B. Necessity and ablation | Deleting just the last-step sentence costs more than deleting the same number of random wo | `results/injection/text_route/e4_scale/QUOTE_LASTDEL.md` | yes |
| B. Necessity and ablation | Placeholder edits are no different from deletion | `results/ablation/shared_or-plan3/paired.png` | yes |
| B. Necessity and ablation | Inkling holds more hops latently than Qwen3-32B | `results/injection/extensions/capacity/capacity_fits.csv` | yes |
| B. Necessity and ablation | Inkling holds more hops latently than Qwen3-32B | `stats/` | **missing** |
| B. Necessity and ablation | Inkling holds more hops latently than Qwen3-32B | `results/injection/extensions/capacity/capacity_curves.png` | yes |
| B. Necessity and ablation | Reasoning length scales with hops; the effort knob changes length, not accuracy | `results/injection/effort_sweep/fig_effort.png` | yes |
| B. Necessity and ablation | Told to write less, the visible reply shrinks but the hidden reasoning does not | `results/injection/extensions/compress/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| B. Necessity and ablation | The no-CoT capacity does not depend on the no-CoT wording | `results/injection/extensions/nocotprompt/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| B. Necessity and ablation | The no-CoT hop limit is set by hops, not clutter | `results/injection/extensions/distractors/fig_distractors.png` | yes |
| C. The CoT as a running record | A chain cut with 3 hops left is worse than asking those 3 hops fresh | `results/injection/extensions/replicate/fig_replicate.png` | yes |
| C. The CoT as a running record | A chain cut with 3 hops left is worse than asking those 3 hops fresh | `results/injection/extensions/mechanism/fig_mechanism.png` | yes |
| C. The CoT as a running record | …and replicates on two more Qwen models | `results/injection/extensions/thirdmodel/fig_thirdmodel.png` | yes |
| C. The CoT as a running record | …and on three more families | `results/injection/extensions/visible/fig_visible.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | …and on three more families | `results/injection/extensions/otherfam/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | …and on three more families | `results/injection/extensions/figpack/fig1_cut_vs_fresh.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | Not fact-list clutter, not greedy decoding | `results/injection/extensions/prunedcut/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | Not fact-list clutter, not greedy decoding | `results/injection/extensions/temp/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | Content, not extra tokens | `results/injection/extensions/filler/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | Holds on state tracking (ball swaps) | `results/injection/extensions/statetrack/` | yes |
| C. The CoT as a running record | Holds on state tracking (ball swaps) | `results/injection/extensions/figpack/fig2_hops_needed.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | One written entity steers the last hop, even a wrong one | `results/injection/extensions/lastent/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | The unwritten hops have to be written before the answer is right | `results/injection/extensions/cutcontinue/fig_cutcontinue.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | The unwritten hops have to be written before the answer is right | `results/injection/extensions/cutcontinue/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| C. The CoT as a running record | One sentence *we* add restating where the chain stands recovers it | `results/injection/extensions/reanchor/` | yes |
| C. The CoT as a running record | Not an answer-leak artifact | `results/injection/text_route/e4_scale/leakcheck_tabB/LEAKCHECK.md` | yes |
| C. The CoT as a running record | The record transfers across models, and the last entity name alone carries it | `results/injection/extensions/transplant/fig_transplant.png` | yes |
| C. The CoT as a running record | At readout, the entity chain carries the answer and the prose does not | `results/loops/text/readout_pre/fig_leaderboard.png` | yes |
| D. Monitorability and context | Swap the last-hop fact in the prompt and the answer flips while the written steps are the  | `results/injection/text_route/e4_scale/fig_ctxswap.png` | yes |
| D. Monitorability and context | A false step only matters while the facts are visible | `results/injection/text_route/e4_scale/CHAINS.md` | yes |
| D. Monitorability and context | A false fact in a *quoted* line moves the answer more than the model's own sentence | `results/injection/text_route/e4_scale/QUOTE_LASTDEL.md` | yes |
| E. Repair when the model keeps reasoning | After one false step, models mostly recover when they keep reasoning | `results/injection/extensions/stats/FINDINGS.md` | yes |
| E. Repair when the model keeps reasoning | "Nearly always corrected" mostly measures edits made after the answer was written | `results/injection/extensions/k7/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| E. Repair when the model keeps reasoning | Repair is always written out, but not always retracted | `results/corruption/repeated/repeated.csv` | yes |
| E. Repair when the model keeps reasoning | Repair is always written out, but not always retracted | `results/injection/leaderboard/extra/four_outcomes.csv` | yes |
| E. Repair when the model keeps reasoning | Repair is always written out, but not always retracted | `results/corruption/same_text/` | yes |
| E. Repair when the model keeps reasoning | Inkling often leaves a false statement unretracted even when its answer is right | `results/injection/extensions/relabel/fig_relabel.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| E. Repair when the model keeps reasoning | Inkling often leaves a false statement unretracted even when its answer is right | `results/injection/extensions/figpack/fig3_false_statements.png` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| E. Repair when the model keeps reasoning | Coherence beats repair on the headline models | `results/injection/extensions/coherentchain/fig_coherentchain.png` | yes |
| E. Repair when the model keeps reasoning | A *consistent* two-step false chain is followed much more | `results/injection/text_route/e4_scale/CHAINS.md` | yes |
| E. Repair when the model keeps reasoning | A *consistent* two-step false chain is followed much more | `results/injection/text_route/e4_scale/fig_budget.png` | yes |
| E. Repair when the model keeps reasoning | Re-inserting the false step breaks Inkling, not Qwen | `results/corruption/repeated/repeated.png` | yes |
| E. Repair when the model keeps reasoning | Dose: consecutive consistent false steps | `results/injection/extensions/chaindose/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| E. Repair when the model keeps reasoning | A recompute monitor is not enough on computed tasks | `results/injection/extensions/compmonitor/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| E. Repair when the model keeps reasoning | Arithmetic: only the last written value is read | `results/injection/extensions/arithlocal/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| E. Repair when the model keeps reasoning | **Loops let the model finish unwritten hops silently**: the same 3-pass-written pre-answer | `results/injection/loops_square/fig_square.png` | yes |
| E. Repair when the model keeps reasoning | Inkling (exact, looped) repairs edits at 1 and 3 passes | `results/loops/fig_loops.png` | yes |
| E. Repair when the model keeps reasoning | Arithmetic chains: CoT needed from 2 steps; a falsified final value is copied | `results/injection/extensions/nonlookup/fig_nonlookup.png` | yes |
| F. Negative controls | MuSiQue: false and re-imposed steps never steer the answer (Qwen3-32B 100% gold in every a | `results/injection/text_route/musique/analysis/fig_ablation.png` | yes |
| F. Negative controls | MuSiQue: false and re-imposed steps never steer the answer (Qwen3-32B 100% gold in every a | `results/ablation/cross-task-robustness/` | yes |
| F. Negative controls | Closed-book TwoHopFact: Qwen's CoT adds nothing (0.733 vs 0.725). Inkling's full CoT (0.43 | `results/injection/text_route/closedbook*` | yes |
| F. Negative controls | MuSiQue k=2–4 needs no CoT (no-CoT 88/90, 90/90), so edits do nothing there; closed-book 2 | `results/injection/extensions/natural/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| F. Negative controls | Routes: 4 claims measured on both text and exact routes agree in direction; cut-vs-fresh h | `results/injection/extensions/routes/` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| F. Negative controls | Hostile review: 11 headline counts recomputed from rows, all match within 1; 8 sentences c | `results/injection/extensions/redteam/FINDINGS.md` | **no**, on `claude/charming-brahmagupta-z40xxc` |
| In flight: owner and ETA | Adam | `results/injection/hub/backlog/2050-adam-ultra-batch.md` | yes |
| G. Multiple comparisons | Tab B claims ledger: 21/23 contrasts survive Holm correction; the two that fail are the pa | `results/injection/extensions/stats/fig_claims.png` | yes |

99 cited files; 29 not yet on main.

## Flags

- **Leaderboard** (`results/injection/leaderboard/`): audit fixes applied; rank only within the 80-item cohort. Do not compare its ranks with the 200-item tab e4 cohort or the 350-row headline.
- **Routes are never pooled.** Text = OpenRouter assistant prefill; exact = native token replay (Qwen3-1.7B, Inkling loops). Each slide states which.
- **Pending:** see *In flight* on the shared page. Deck figures marked **no** above need their branch merged to main before 5:00.

## Figures on main with no claim on the shared page (2 in 2 folders)

These have **no stated n or route**. Do not put one on a slide until its owner adds a row to the shared page.

- `results/ablation/qwen17-frozen-pilot/`: 1 figure (paired)
- `results/replay/qwen17-frozen-heldout-k1-k5/`: 1 figure (accuracy_by_hop)

Covered by a cited folder but not cited by file: 105 figures (per-arm breakdowns).
