# Does a model's written reasoning drive its answer? A plain-English summary

MAIA-AISF hackathon, 6 December 2026. The team's single entry point is `results/compiled/HUMAN_SUMMARY.md` (tab A); this is tab e4's longer version. Every number below names its source file in parentheses. Where sources disagree, the corrected value from `results/final/CORRECTIONS.md` is used. Terms in *italics* are defined in the glossary at the end.

## 1. The question

Reasoning models write out their thinking before answering. Does that written reasoning actually cause the answer, or is it decoration? We tested this by editing the reasoning: planting a false step, cutting the text short, or deleting parts of it. We then checked whether the answer changed. The models were Inkling 2 Mini, the Qwen3 family (1.7B to 32B, plus 30B-A3B and Qwen3.5-9B) and, for some tests, Phi-4, GLM and Llama 3.3 70B. The tasks were multi-hop lookup puzzles: the facts are in the prompt, and the model must follow a chain of *k* links (*hops*) to reach one of four options.

## 2. The answer in one sentence

**Yes, through its last written step: the answer is the last written entity, looked up in the current context.** The models need their reasoning. When forced to answer, though, they read off the last step they wrote and look it up in the facts they were given. Edits further back are ignored, or repaired if the model keeps writing (`results/SHARED_RESULTS.md`, "Key idea").

## 3. Findings

**1. The written reasoning is needed.** Without it, accuracy falls to guessing on long chains. With no reasoning, Qwen3-32B and Inkling are both at the 25% guessing rate by 7 hops (Qwen3-32B 8/30, Inkling 6/30 at k=7). With reasoning, both score 30/30 at every k from 1 to 8 (30 items per k, *text route*; `results/final/figs/samples/README_F2.md`). On 200 held-out items per model, three more Qwen sizes score 22–29% without reasoning and 99.5–100% with it (`results/final/FINAL_RESULTS.md` B1). On the *exact route*, emptying Qwen3-1.7B's reasoning drops it from 29/30 to 15/30, −46.7 pp [−63, −30] (`results/SHARED_RESULTS.md` B). Figures: `FIGURES/06_e4_final/06_f2c_nocot_vs_hops.png`, `FIGURES/01_deck/10_paired.png`.

**2. The forced answer follows a false last step; earlier false steps do nothing.** Replace the last written step with a wrong entity and force an answer. Qwen3-32B then picks the wrong option implied by it in 284/329 *clean* rows (86.3% [82.2, 89.6]). Qwen3-14B does so in 86/90 (95.6% [89.1, 98.3]), and Qwen3-30B-A3B and Qwen3.5-9B in 90/95 and 81/83. The same edit one or more steps earlier moves the answer in 2/748 rows (0.3% [0.1, 1.0]), and a true-step control in 0/287 (`results/final/FINAL_RESULTS.md` A1, A3). On the exact route, Qwen3-1.7B follows 12/22 (54.5% [34.7, 73.1]) vs 0/22 for the control and 1/36 for earlier steps (A2). Inkling resists more on its own short chains: 28% pooled over 1–8 hops (84/295 [23.6, 33.9]), but 29/42 (69% [54, 81]) at 5–8 hops (A1, A4; `CORRECTIONS.md` #4). Figure: `FIGURES/06_e4_final/02_f1b_false_step_by_position.png`.

**3. The answer lives at the end of the reasoning.** Cutting off the last 2% (about 4 words) already costs Qwen3-32B 12 points (97% → 86%, −12 pp [−19, −5]). Cutting the last 25% costs 49 points [−61, −38], while deleting 50% of words at random costs −4 [−9, +0] (n≈79 per arm, text; `FINAL_RESULTS.md` B2). Position matters, not amount: a 25% block removed from the end drops Inkling from 0.85 to 0.50 and Qwen3-32B from 0.95 to 0.48, while the same block removed from anywhere else costs nothing (`SHARED_RESULTS.md` B). Native Inkling replay agrees: at 3 passes, cutting the last 25% gives 38/80 against 52/80 for a random 25%, a difference of −18 pp [−29, −6] (exact; `FINAL_RESULTS.md` 2.11). Figures: `FIGURES/07_francesco_text_route/01_fig_cliff.png`, `FIGURES/08_surge/03_block_position__block_position.png`, `FIGURES/05_milly_loops/01_fig_square.png`.

**4. The last entity is looked up in the current context.** The model's own reasoning is left untouched, and only the prompt fact behind its last step is swapped. The answer then moves to the swapped option 102/102 times for Qwen3-14B (100% [96.4, 100]) and 82/83 for Qwen3.5-9B, against 0/327 with no swap (text; `FINAL_RESULTS.md` D1). A direct 2×2 test on 20 items per cell agrees for Inkling and Qwen3-32B. A false last entity is followed 20/20 and 18/20, and a swapped fact 20/20 and 20/20. With both edits, the model picks the third option 20/20 and 17/20. A false earlier step leaves the answer correct 18/20 and 17/20 (`results/final/figs/samples/README_F1.md`). Figures: `FIGURES/06_e4_final/10_fig_ctxswap.png`, `FIGURES/06_e4_final/01_f1a_conflict_2x2.png`.

**5. The reasoning is a running record, not a plan the model can finish silently.** Cut a model's correct chain with 3 hops left and force an answer. It does worse than when the same 3 hops are asked as a fresh question: Inkling 65/105 vs 105/105 (+38 pp [+29, +48]), Qwen3-32B 55/113 vs 91/113 (+32 [+21, +42]) (text; `FINAL_RESULTS.md` 2.1). The fresh question wins on all 7 models tested, by 27 to 55 points (`README_F1.md`). Adding one sentence that states the remaining question recovers 48/50 (Inkling) and 40/52 (Qwen). Restating the current entity alone recovers less, 37/50 and 23/52 (`CORRECTIONS.md` #23). Figure: `FIGURES/06_e4_final/03_f1c_cut_vs_fresh.png`.

**6. More internal computation lets Inkling finish unwritten steps.** Inkling can run each token through its network 1, 3 or 5 times (*loop passes*). The same cut-short reasoning, read with 3 passes instead of 1, is answered correctly 57/80 instead of 31/80 (+32 pp [+20, +45]). Five passes add nothing (57/80, 0 [−8, +8]) (exact, run `square-20261206-154621`; `FINAL_RESULTS.md` 2.11). Figures: `FIGURES/06_e4_final/07_fig_loops_grid_pct.png`, `FIGURES/01_deck/04_fig03_loops.png`.

**7. Given room to keep writing, models repair one false step, mostly because the answer was already written.** After one false step, the model ends on the wrong answer in only 1.8% of rows for Qwen3-32B (20/1,120 [1.0, 2.7]) and 5.9% for Inkling (65/1,109 [4.0, 7.7]) (`CORRECTIONS.md` #1; `FINAL_RESULTS.md` E1). But when the edit lands *before* the answer is written, Inkling follows it 60/262 times (22.9% [18.2, 28.4]), against 1/247 after (`SHARED_RESULTS.md` E). Two false steps that agree with each other get through 26% [18, 37] (Inkling, 21/80) and 35% [27, 45] (Qwen3-32B, 36/102) of the time (`SHARED_RESULTS.md` E). In 3,619 single-false-step rows, every repair is written out; none is hidden (`CORRECTIONS.md` #17). Figures: `FIGURES/09_extensions/36_k7__fig_k7.png`, `FIGURES/09_extensions/08_coherentchain__fig_coherentchain.png`.

**8. Monitors must check the facts, not just the reasoning.** A cheap fact-checking monitor (gpt-4o-mini) given the prompt facts flags 126/150 false steps for Inkling (84.0% [77, 89]) and 127/150 for Qwen3-32B (84.7% [78, 90]), at 6–7% false alarms. Without the facts, its detection on Qwen falls to 25%, with 17% false alarms (text; `results/injection/surge/monitor_falsestep/RESULT.md`). A tampered fact behind a true, unedited last step (finding 4) cannot be seen in the reasoning at all. Rule-based faithfulness scores read only the reasoning, and they rate the same Qwen models 0.94–0.99 (`FINAL_RESULTS.md` D4). Figures: `FIGURES/08_surge/13_monitor_falsestep__monitor_falsestep.png`, `FIGURES/01_deck/06_fig05_monitor.png`.

## 4. What surprised us, and what did not hold up

**Surprises**

- Inkling's resistance is in the text it writes, not in how it reads. Given an identical neutral prefix, Inkling follows a false last step 39/40 times, level with Qwen3-14B (39/40) (`SHARED_RESULTS.md` A, `results/corruption/same_text/`).
- In arithmetic chains, only the last written value is read. A false value 1–3 steps before the end, with true lines after it, is followed 0/32 times. If the later lines are recomputed from it, it is followed 32/32 (`SHARED_RESULTS.md` E).
- On MuSiQue (natural questions), Inkling's own long reasoning *hurts* at k=4: 0.63 vs 0.93 with no reasoning (n=30). False steps never steer the answer there, but MuSiQue needs no reasoning at k=2–4, and "foil 0%" holds by construction (`CORRECTIONS.md` #12).
- Without reasoning, Inkling completes about one more hop than Qwen3-32B: 5.40 vs 4.35 hops, difference 1.05 [0.45, 1.50] (`CORRECTIONS.md` #6).

**Corrected or withdrawn** (`results/final/CORRECTIONS.md`; stale rows in `results/final/all_experiments.csv`)

- "One false step is nearly always corrected (98–99%)" holds only at k≤5. Inkling follows 10/140 at k=6 and 34/177 at k=7 (#16).
- "Cutting the last 25% lands at the no-reasoning floor" is wrong. It stays above the floor: Inkling +12 pp [+1, +22], Qwen3-32B +16 [+5, +29] (#3).
- Inkling's pooled 25–28% follow rate mixes depths. Cite per-depth rates: 14% at k=2–4, 84% (clean) at k=6–8 (#4).
- The Qwen3-32B continued-false-step count was 15/888. Use 20/1,120 from the grown shards (#1).
- "0 silent / 2,868" and "0/487" are replaced by "no hidden recovery in 3,619 single-false-step rows" (#17).
- The 30B-A3B context-swap count 92/92 is stale. The current value is 139/139, and the Lead holds it pending audit; the deck uses Qwen3-14B only (#14, `summary.md`).
- "Deleting the last-step sentence costs more than random words" depends on how parse failures are scored (#7). The placeholder null is near ceiling (#8). `entities_only` retention of 97–100% is text-route only: the exact route gives 30/80 vs 57/80, with a different cut point (#25).
- Pooled "323/323, 41/41" monitor catches mix single and re-imposed false steps. Single-step Inkling is 113/113 (`results/compiled/CLAIMS_CHECK.md` M2).
- **Excluded:** the exact Qwen3-1.7B continue-from-edit run failed its identity gate (0/4 pairs) (#20). **Stale, do not quote:** hub notes 1955, 2002, 2003 and 2004 (#19), the first text-route snapshot `or_text_prefill_v1`, the legacy full-trace ablation, and the `qwen17-frozen-pilot` 5-item pilots (`all_experiments.csv`).

## 5. Caveats

- **Routes are never pooled.** Most results use the *text route*, which conditions on edited text and does not replay exact tokens. The exact route covers only Qwen3-1.7B (k≤5, 22–30 items) and native Inkling loops (80 items) (`SHARED_RESULTS.md`, "Caveats").
- **Scope.** The mechanism is shown for in-context lookup puzzles, plus constructed arithmetic and ball-swap state tracking. No natural item reaches k≥5, and cut-vs-fresh has no exact-route check (`SHARED_RESULTS.md` F).
- **Sample sizes.** The 2×2 test uses 20 items per cell, and the cross-model transfer pilot uses 12. Cohorts differ (80, 200 and 350 rows, and 22–30 exact items) and are labelled, not pooled. Wilson intervals on multi-row cells are too narrow when rows share items (`FINAL_RESULTS.md` §3 conventions).
- **Parse failures.** Inkling's unparseable forced answers are excluded and are not random. They reach about 56% in one arm (45/80, no_punct_one_line) (`SHARED_RESULTS.md`, "Caveats").
- **Providers.** Qwen3-32B ran on DeepInfra and Inkling (3 passes) on PrimeIntellect. Inkling's pass count on OpenRouter is not verified. Llama 3.3 70B ran on DeepInfra in one lane and Groq in another, and the gpt-oss and DeepSeek-R1 providers are not recorded. The Qwen3-1.7B revision differs between code and results (`CORRECTIONS.md` #21).
- **Not rebuildable from the repo alone.** `src.eval.headline`, `src.eval.cliff`, `src.cot.leaderboard` and `scripts/e4_refresh.sh` read `.runs/`, which is not in git. Counts recount from committed rows, but those figures cannot be redrawn. The context-swap leak filter needs CoT text that is not committed (`CORRECTIONS.md` #22). Tab A's transplant has a figure only; its raw rows are not committed.

## 6. Where to look

- **Every experiment (211 rows after the late-results pass, with status):** `results/final/ALL_EXPERIMENTS.md` and `results/final/all_experiments.csv`.
- **Narrative with full tables and CIs:** `results/final/FINAL_RESULTS.md`. **Corrections:** `results/final/CORRECTIONS.md`.
- **Deck source and deck plan v2 (8 slides plus backups):** `results/SHARED_RESULTS.md`.
- **Figures:** `FIGURES/README.md` (142 figures in 10 sections, with captions) and the gallery `FIGURES/index.html`. Sample figures with notes: `results/final/figs/samples/README_F1.md`, `README_F2.md`.
- **Reproduction (committed rows, no model calls):** `python3 -m src.eval.headline_leakcheck` (last-step headline), `python -m src.cot.ext.stats` (continuation ledger, 21/23 claims survive Holm correction), `python3 -m src.eval.plot_sample_f1` and `git fetch origin && python3 -m src.eval.plot_sample_f2` (sample figures), `python -m src.compiled.collect_figures` (FIGURES/), `python3 scripts/merge_catalog.py` (catalogue). Native Inkling counts recount from `results/loops/square/rows.jsonl`. A rerun needs a GPU: `modal run src/loops/modal_app.py --action square --src-run loops-20261206-152301 --loops 5,3,1`.

## 7. Glossary

- **Hop:** one lookup step in a puzzle, for example "A's manager is B". **k** is the number of hops from the question to the answer.
- **d = k − hop:** how far from the end a step is. d = 1 is the last intermediate step before the answer; d ≥ 2 means earlier steps.
- **False step / foil:** a planted wrong entity, and the wrong answer option it leads to. "Followed" means the answer became the foil.
- **Forced readout:** we stop the reasoning and make the model output one option letter (A–D) immediately.
- **Pre-answer cut:** the reasoning is cut just before it first states the final answer, so the answer cannot simply be copied.
- **Clean (leak filter):** only rows whose cut reasoning does not already name the answer are kept.
- **Loop passes:** Inkling can run each token through its network several times. Three passes is its normal setting; one and five are off-distribution.
- **Text route vs exact route:** on the *text route*, the edited reasoning is given to a hosted model as an assistant prefill. This conditions on text and is not an exact replay. The *exact route* replays the model's own tokens natively, on Modal for Qwen3-1.7B and a B200 GPU for Inkling. Results from the two are never pooled.
- **No-CoT:** the model answers immediately, with no written reasoning ("chain of thought").
- **pp / CI:** percentage points; 95% confidence interval in square brackets.
