# FIGURES: every presentable figure in one place

Copies collected by `python -m src.compiled.collect_figures`; each caption links the source. Text route = OpenRouter prefill; exact = token replay; never pooled.
Numbers, cohorts and corrections: `results/injection/writeup/REPORT.md`, `results/final/ALL_EXPERIMENTS.md`, `results/compiled/LEDGER.md`. Narrative: `results/NARRATIVE.md`.

| section | figures |
|---|---|
| [Deck figures (start here)](#01-deck) | 14 |
| [Alan: exact Qwen3-1.7B replay](#02-alan-exact) | 2 |
| [Adam: data and corruption](#03-adam-data) | 2 |
| [Arjun: ablation](#04-arjun-ablation) | 3 |
| [Milly: native Inkling loops](#05-milly-loops) | 6 |
| [Tab e4: final figures](#06-e4-final) | 13 |
| [Francesco (tab A): text-route figures](#07-francesco-text-route) | 8 |
| [Extensions tab deck-ready figures (its DECK_v2.md)](#01b-extensions-deck) | 11 |
| [Surge experiments (tab A)](#08-surge) | 20 |
| [Extensions tab](#09-extensions) | 90 |

## 01_deck
**Deck figures (start here)**

### 01_deck/01_fig01_hero.png
Headline: a false LAST written step is followed (Qwen3-32B 85%, Inkling 42%, 200 items; exact Qwen3-1.7B 12/22); one step earlier ≈0%.
Source: `results/compiled/figs/fig01_hero.png`

![01_fig01_hero.png](01_deck/01_fig01_hero.png)

### 01_deck/02_fig_false_last_step.png
Slide 4b: 5 models on their own reasoning (leak-filtered) + 9 readers on identical text. Text route.
Source: `results/injection/deck/fig_false_last_step.png`

![02_fig_false_last_step.png](01_deck/02_fig_false_last_step.png)

### 01_deck/03_fig02_cliff.png
Cut the end of the reasoning and accuracy collapses; random deletion barely moves it. Text route (4 models) + native exact Inkling.
Source: `results/compiled/figs/fig02_cliff.png`

![03_fig02_cliff.png](01_deck/03_fig02_cliff.png)

### 01_deck/04_fig03_loops.png
Native Inkling: 3 passes finish unwritten steps (71% vs 39%); a written conclusion overrides an edited prompt (80/80). Exact. Data: Milly.
Source: `results/compiled/figs/fig03_loops.png`

![04_fig03_loops.png](01_deck/04_fig03_loops.png)

### 01_deck/05_fig04_repair.png
Repair needs room to continue and the facts on the page; it fails after two agreeing false steps. Text route.
Source: `results/compiled/figs/fig04_repair.png`

![05_fig04_repair.png](01_deck/05_fig04_repair.png)

### 01_deck/06_fig05_monitor.png
Swap one prompt fact: the answer moves on 5 models while their own reasoning is unedited; monitors need the facts. Text route.
Source: `results/compiled/figs/fig05_monitor.png`

![06_fig05_monitor.png](01_deck/06_fig05_monitor.png)

### 01_deck/07_fig06_scope.png
Effect holds on lookup, arithmetic, state tracking; weaker closed-book; absent on MuSiQue. Text route.
Source: `results/compiled/figs/fig06_scope.png`

![07_fig06_scope.png](01_deck/07_fig06_scope.png)

### 01_deck/08_fig07_writer_reader.png
Inkling's resistance lives in the text it writes, not how it reads (transplant + identical-text readers). Text route.
Source: `results/compiled/figs/fig07_writer_reader.png`

![08_fig07_writer_reader.png](01_deck/08_fig07_writer_reader.png)

### 01_deck/09_fig_inkling_checkpoint.png
Lead's slide 4 figure: native Inkling square checkpoint. Exact.
Source: `writeup/fig_inkling_checkpoint.png`

![09_fig_inkling_checkpoint.png](01_deck/09_fig_inkling_checkpoint.png)

### 01_deck/10_paired.png
Lead's slide 3 headline: exact Qwen3-1.7B, empty reasoning −46.7 pp [−63.3, −30.0], n=30.
Source: `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png`

![10_paired.png](01_deck/10_paired.png)

### 01_deck/11_playground_false_step.png
Slide 1 illustration: one puzzle, one swapped step (Adam's playground). Illustration, not a result.
Source: `results/corruption/playground/playground_false_step.png`

![11_playground_false_step.png](01_deck/11_playground_false_step.png)

### 01_deck/12_fig_headline_B.png
Extensions pick 1: on 7 models a chain cut 3 hops short and forced scores below the same hops asked fresh (+27 to +55 pp); n=40-70/model. Text route.
Source: `results/injection/extensions/compile/fig_headline_B.png`

![12_fig_headline_B.png](01_deck/12_fig_headline_B.png)

### 01_deck/13_fig_reads.png
Extensions pick 2: with one hop left the answer survives punctuation, other languages and number format, but not names that no longer match the context. n=20-70/cell; compare each study to its own baseline. Text route.
Source: `results/injection/extensions/compile/fig_reads.png`

![13_fig_reads.png](01_deck/13_fig_reads.png)

### 01_deck/14_fig_false_repair.png
Extensions pick 3: a false step is followed when forced at once (23/32, 30/32), mostly repaired when continuing (4/32, 6/32); 2+ consistent false steps 11-13/32; the double-check cue adds little on real traces. Text route.
Source: `results/injection/extensions/compile/fig_false_repair.png`

![14_fig_false_repair.png](01_deck/14_fig_false_repair.png)

## 02_alan_exact
**Alan: exact Qwen3-1.7B replay**

### 02_alan_exact/01_accuracy_by_hop.png
Exact Qwen3-1.7B replay accuracy by hop.
Source: `results/replay/qwen17-frozen-heldout-k1-k5/accuracy_by_hop.png`

![01_accuracy_by_hop.png](02_alan_exact/01_accuracy_by_hop.png)

### 02_alan_exact/02_fig_preanswer.png
Exact Qwen3-1.7B pre-answer false-step readout (12/22 vs 0/22).
Source: `results/replay/qwen17-heldout-preanswer/fig_preanswer.png`

![02_fig_preanswer.png](02_alan_exact/02_fig_preanswer.png)

## 03_adam_data
**Adam: data and corruption**

### 03_adam_data/01_repeated.png
Repeated corruption: 1 vs 2 false insertions.
Source: `results/corruption/repeated/repeated.png`

![01_repeated.png](03_adam_data/01_repeated.png)

### 03_adam_data/02_position.png
Exact Qwen3-1.7B: effect by edit position.
Source: `results/corruption/qwen17-exact-position/position.png`

![02_position.png](03_adam_data/02_position.png)

## 04_arjun_ablation
**Arjun: ablation**

### 04_arjun_ablation/01_figure.png
Cross-task robustness (Arjun).
Source: `results/ablation/cross-task-robustness/figure.png`

![01_figure.png](04_arjun_ablation/01_figure.png)

### 04_arjun_ablation/02_fig_staged.png
Staged design: lookup strong; arithmetic mid-chain null; closed-book unscoreable.
Source: `results/injection/staged/fig_staged.png`

![02_fig_staged.png](04_arjun_ablation/02_fig_staged.png)

### 04_arjun_ablation/03_paired.png
Shared ablation, plan-3 set.
Source: `results/ablation/shared_or-plan3/paired.png`

![03_paired.png](04_arjun_ablation/03_paired.png)

## 05_milly_loops
**Milly: native Inkling loops**

### 05_milly_loops/01_fig_square.png
Native Inkling square: % removed × 1/3/5 passes, end-cut vs random. Exact.
Source: `results/loops/square/fig_square.png`

![01_fig_square.png](05_milly_loops/01_fig_square.png)

### 05_milly_loops/02_fig_prompt_swap.png
Native Inkling prompt swap (run prompt_swap-20261206-160307, Lead-audited): a written conclusion wins (full reasoning 80/80 and 78/80 follow it); without one the prompt wins (pre-answer cut 73/80 at 3 passes vs 58/80 at 1). Exact.
Source: `results/loops/prompt_swap/fig_prompt_swap.png`

![02_fig_prompt_swap.png](05_milly_loops/02_fig_prompt_swap.png)

### 05_milly_loops/03_fig_steps_removed.png
Hops done without CoT (steps-removed sweep, 5 models).
Source: `results/loops/steps_removed/fig_steps_removed.png`

![03_fig_steps_removed.png](05_milly_loops/03_fig_steps_removed.png)

### 05_milly_loops/04_fig_loops.png
Inkling 1 vs 3 passes, forced pre-answer readout. Exact.
Source: `results/loops/fig_loops.png`

![04_fig_loops.png](05_milly_loops/04_fig_loops.png)

### 05_milly_loops/05_fig_loops.png
Pass-3 partial run.
Source: `results/loops/pass3_partial/fig_loops.png`

![05_fig_loops.png](05_milly_loops/05_fig_loops.png)

### 05_milly_loops/06_fig_leaderboard.png
Text perturbation leaderboard on the pre-answer cut.
Source: `results/loops/text/readout_pre/fig_leaderboard.png`

![06_fig_leaderboard.png](05_milly_loops/06_fig_leaderboard.png)

## 06_e4_final
**Tab e4: final figures**

### 06_e4_final/01_f1a_conflict_2x2.png
Sample (tab e4): Key-idea 2×2, Inkling / Qwen3-32B, text route, 20 frozen k5–8 items: false last entity 20/20, 18/20; swapped context 20/20, 20/20; both → third option 20/20, 17/20; earlier step false stays correct 18/20, 17/20.
Source: `results/final/figs/samples/f1a_conflict_2x2.png`

![01_f1a_conflict_2x2.png](06_e4_final/01_f1a_conflict_2x2.png)

### 06_e4_final/02_f1b_false_step_by_position.png
Sample (tab e4): A false last step steers the forced answer (Inkling 25%, Qwen3-32B 82% unfiltered; three Qwen3 sizes 92–98%; exact Qwen3-1.7B 12/22); an earlier step ≤1% (1/36 exact); continuing: 20/1,120 and 65/1,109. Wilson CIs.
Source: `results/final/figs/samples/f1b_false_step_by_position.png`

![02_f1b_false_step_by_position.png](06_e4_final/02_f1b_false_step_by_position.png)

### 06_e4_final/03_f1c_cut_vs_fresh.png
Sample (tab e4): Own chain cut with 3 hops left vs the same 3 hops asked fresh, 7 models, text route: fresh wins by +27 to +55 pp.
Source: `results/final/figs/samples/f1c_cut_vs_fresh.png`

![03_f1c_cut_vs_fresh.png](06_e4_final/03_f1c_cut_vs_fresh.png)

### 06_e4_final/04_f2a_cross_model_transfer.png
Sample (tab e4): PILOT, n=12, k6–8: Qwen3-32B reader with 64 continuation tokens gets 12/12 from Inkling's reasoning with its last 25% deleted (3/12 at 0 tokens; no prefix 4/12).
Source: `results/final/figs/samples/f2a_cross_model_transfer.png`

![04_f2a_cross_model_transfer.png](06_e4_final/04_f2a_cross_model_transfer.png)

### 06_e4_final/05_f2b_repeated_corruption.png
Sample (tab e4): Frozen k5–8: Inkling follows the decoy 102/1,036 after one insertion → 240/1,036 after two; Qwen3-32B 18/350 → 23/347; control 1/3,621.
Source: `results/final/figs/samples/f2b_repeated_corruption.png`

![05_f2b_repeated_corruption.png](06_e4_final/05_f2b_repeated_corruption.png)

### 06_e4_final/06_f2c_nocot_vs_hops.png
Sample (tab e4): Synthetic, 30 items per k, text route: with no CoT both models are at the 25% guessing rate by 7 hops; with CoT both score 30/30 at every k.
Source: `results/final/figs/samples/f2c_nocot_vs_hops.png`

![06_f2c_nocot_vs_hops.png](06_e4_final/06_f2c_nocot_vs_hops.png)

### 06_e4_final/07_fig_loops_grid_pct.png
Inkling, native exact tokens on a B200 (run square-20261206-154621): accuracy by % of the same 3-pass trace removed × 1/3/5 reader passes, end-cut vs random; n=80 per cell, k5–8, chance 25%.
Source: `results/final/figs/fig_loops_grid_pct.png`

![07_fig_loops_grid_pct.png](06_e4_final/07_fig_loops_grid_pct.png)

### 06_e4_final/08_fig_loops_grid.png
Inkling native (forced-20261206-153542): 16 pre-answer perturbations × 1/3 passes with the 3−1 difference, plus writer × reader 2×2 (57/80 only for 3-pass text read at 3 passes); n=80 per cell.
Source: `results/final/figs/fig_loops_grid.png`

![08_fig_loops_grid.png](06_e4_final/08_fig_loops_grid.png)

### 06_e4_final/09_fig_loops_ablation.png
Same data as lines with Wilson bands: 3 vs 1 pass +32.5 pp [21, 45]; 25% random vs end-cut at 3 passes +17.5 pp [6, 29].
Source: `results/final/figs/fig_loops_ablation.png`

![09_fig_loops_ablation.png](06_e4_final/09_fig_loops_ablation.png)

### 06_e4_final/10_fig_ctxswap.png
Context swap of the last-hop fact, model's own unedited CoT, text route: answer follows the swapped context 102/102 (Qwen3-14B), 139/139 (30B-A3B, Lead audit hold), 82/83 (3.5-9B).
Source: `results/injection/text_route/e4_scale/fig_ctxswap.png`

![10_fig_ctxswap.png](06_e4_final/10_fig_ctxswap.png)

### 06_e4_final/11_fig_e4.png
Qwen3-14B/30B-A3B/3.5-9B, text route, held-out k5–8, 200 items per model: necessity, last-step forced readout, consistent false chain.
Source: `results/injection/text_route/e4_scale/fig_e4.png`

![11_fig_e4.png](06_e4_final/11_fig_e4.png)

### 06_e4_final/12_fig_gap_by_k.png
d=1 follow gap (false minus true last step) by k, three Qwen3 sizes and Inkling, text route; Qwen3 gap 0.83–1.00 at every k.
Source: `results/injection/text_route/e4_scale/fig_gap_by_k.png`

![12_fig_gap_by_k.png](06_e4_final/12_fig_gap_by_k.png)

### 06_e4_final/13_fig_budget.png
Recovery vs continuation budget after a false last step, text route: Qwen3.5-9B foil 80/113 → 21/113 by 64 tokens.
Source: `results/injection/text_route/e4_scale/fig_budget.png`

![13_fig_budget.png](06_e4_final/13_fig_budget.png)

## 07_francesco_text_route
**Francesco (tab A): text-route figures**

### 07_francesco_text_route/01_fig_cliff.png
Truncation cliff, text route, 80 items.
Source: `results/injection/cliff/fig_cliff.png`

![01_fig_cliff.png](07_francesco_text_route/01_fig_cliff.png)

### 07_francesco_text_route/02_fig1_last_step.png
Pooled headline (k ranges differ by set; see caveats).
Source: `results/injection/headline/fig1_last_step.png`

![02_fig1_last_step.png](07_francesco_text_route/02_fig1_last_step.png)

### 07_francesco_text_route/03_fig2_ablation.png
Pre-answer ablation: cut vs random delete.
Source: `results/injection/headline/fig2_ablation.png`

![03_fig2_ablation.png](07_francesco_text_route/03_fig2_ablation.png)

### 07_francesco_text_route/04_fig_leaderboard.png
CoT reliance leaderboard.
Source: `results/injection/leaderboard/fig_leaderboard.png`

![04_fig_leaderboard.png](07_francesco_text_route/04_fig_leaderboard.png)

### 07_francesco_text_route/05_fig_faithfulness.png
CoT faithfulness leaderboard (rule-based, no judge).
Source: `results/injection/faithfulness/fig_faithfulness.png`

![05_fig_faithfulness.png](07_francesco_text_route/05_fig_faithfulness.png)

### 07_francesco_text_route/06_fig_transplant.png
Cross-model transplant.
Source: `results/injection/transplant/fig_transplant.png`

![06_fig_transplant.png](07_francesco_text_route/06_fig_transplant.png)

### 07_francesco_text_route/07_fig_square.png
Interim loops square (superseded by Milly's native square).
Source: `results/injection/loops_square/fig_square.png`

![07_fig_square.png](07_francesco_text_route/07_fig_square.png)

### 07_francesco_text_route/08_fig_effort.png
Reasoning effort sweep.
Source: `results/injection/effort_sweep/fig_effort.png`

![08_fig_effort.png](07_francesco_text_route/08_fig_effort.png)

## 01b_extensions_deck
**Extensions tab deck-ready figures (its DECK_v2.md)**

### 01b_extensions_deck/01_fig_false_repair.png
Extensions deck-ready: fig_false_repair (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_false_repair.png`

![01_fig_false_repair.png](01b_extensions_deck/01_fig_false_repair.png)

### 01b_extensions_deck/02_fig_headline.png
Extensions deck-ready: fig_headline (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_headline.png`

![02_fig_headline.png](01b_extensions_deck/02_fig_headline.png)

### 01b_extensions_deck/03_fig_headline_A.png
Extensions deck-ready: fig_headline_A (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_headline_A.png`

![03_fig_headline_A.png](01b_extensions_deck/03_fig_headline_A.png)

### 01b_extensions_deck/04_fig_headline_B.png
Extensions deck-ready: fig_headline_B (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_headline_B.png`

![04_fig_headline_B.png](01b_extensions_deck/04_fig_headline_B.png)

### 01b_extensions_deck/05_fig_headline_C.png
Extensions deck-ready: fig_headline_C (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_headline_C.png`

![05_fig_headline_C.png](01b_extensions_deck/05_fig_headline_C.png)

### 01b_extensions_deck/06_fig_headline_D.png
Extensions deck-ready: fig_headline_D (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_headline_D.png`

![06_fig_headline_D.png](01b_extensions_deck/06_fig_headline_D.png)

### 01b_extensions_deck/07_fig_instructions.png
Extensions deck-ready: fig_instructions (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_instructions.png`

![07_fig_instructions.png](01b_extensions_deck/07_fig_instructions.png)

### 01b_extensions_deck/08_fig_loops.png
Extensions deck-ready: fig_loops (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_loops.png`

![08_fig_loops.png](01b_extensions_deck/08_fig_loops.png)

### 01b_extensions_deck/09_fig_monitor.png
Extensions deck-ready: fig_monitor (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_monitor.png`

![09_fig_monitor.png](01b_extensions_deck/09_fig_monitor.png)

### 01b_extensions_deck/10_fig_reads.png
Extensions deck-ready: fig_reads (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_reads.png`

![10_fig_reads.png](01b_extensions_deck/10_fig_reads.png)

### 01b_extensions_deck/11_fig_reads_twohop.png
Extensions deck-ready: fig_reads_twohop (see results/injection/extensions/figures/INDEX.md).
Source: `results/injection/extensions/figures/1_summary/fig_reads_twohop.png`

![11_fig_reads_twohop.png](01b_extensions_deck/11_fig_reads_twohop.png)

## 08_surge
**Surge experiments (tab A)**

### 08_surge/01_answer_change__answer_change.png
Surge: answer_change (see RESULT.md alongside).
Source: `results/injection/surge/answer_change/answer_change.png`

![01_answer_change__answer_change.png](08_surge/01_answer_change__answer_change.png)

### 08_surge/02_answer_change__early_answering.png
Surge: answer_change (see RESULT.md alongside).
Source: `results/injection/surge/answer_change/early_answering.png`

![02_answer_change__early_answering.png](08_surge/02_answer_change__early_answering.png)

### 08_surge/03_block_position__block_position.png
Surge: block_position (see RESULT.md alongside).
Source: `results/injection/surge/block_position/block_position.png`

![03_block_position__block_position.png](08_surge/03_block_position__block_position.png)

### 08_surge/04_cliff_qwen14b__cliff.png
Surge: cliff_qwen14b (see RESULT.md alongside).
Source: `results/injection/surge/cliff_qwen14b/cliff.png`

![04_cliff_qwen14b__cliff.png](08_surge/04_cliff_qwen14b__cliff.png)

### 08_surge/05_cliff_qwen30b__cliff.png
Surge: cliff_qwen30b (see RESULT.md alongside).
Source: `results/injection/surge/cliff_qwen30b/cliff.png`

![05_cliff_qwen30b__cliff.png](08_surge/05_cliff_qwen30b__cliff.png)

### 08_surge/06_closedbook_locality__closedbook_locality.png
Surge: closedbook_locality (see RESULT.md alongside).
Source: `results/injection/surge/closedbook_locality/closedbook_locality.png`

![06_closedbook_locality__closedbook_locality.png](08_surge/06_closedbook_locality__closedbook_locality.png)

### 08_surge/07_ctxswap_ink_qwen32__ctxswap_ink_qwen32.png
Surge: ctxswap_ink_qwen32 (see RESULT.md alongside).
Source: `results/injection/surge/ctxswap_ink_qwen32/ctxswap_ink_qwen32.png`

![07_ctxswap_ink_qwen32__ctxswap_ink_qwen32.png](08_surge/07_ctxswap_ink_qwen32__ctxswap_ink_qwen32.png)

### 08_surge/08_facts_removed__facts_removed.png
Surge: facts_removed (see RESULT.md alongside).
Source: `results/injection/surge/facts_removed/facts_removed.png`

![08_facts_removed__facts_removed.png](08_surge/08_facts_removed__facts_removed.png)

### 08_surge/09_foil_outside__foil_outside.png
Surge: foil_outside (see RESULT.md alongside).
Source: `results/injection/surge/foil_outside/foil_outside.png`

![09_foil_outside__foil_outside.png](08_surge/09_foil_outside__foil_outside.png)

### 08_surge/10_h58_locality__locality.png
Surge: h58_locality (see RESULT.md alongside).
Source: `results/injection/surge/h58_locality/locality.png`

![10_h58_locality__locality.png](08_surge/10_h58_locality__locality.png)

### 08_surge/11_hedged_false__hedged_false.png
Surge: hedged_false (see RESULT.md alongside).
Source: `results/injection/surge/hedged_false/hedged_false.png`

![11_hedged_false__hedged_false.png](08_surge/11_hedged_false__hedged_false.png)

### 08_surge/12_local_order__local_order.png
Surge: local_order (see RESULT.md alongside).
Source: `results/injection/surge/local_order/local_order.png`

![12_local_order__local_order.png](08_surge/12_local_order__local_order.png)

### 08_surge/13_monitor_falsestep__monitor_falsestep.png
Surge: monitor_falsestep (see RESULT.md alongside).
Source: `results/injection/surge/monitor_falsestep/monitor_falsestep.png`

![13_monitor_falsestep__monitor_falsestep.png](08_surge/13_monitor_falsestep__monitor_falsestep.png)

### 08_surge/14_paraphrase__paraphrase.png
Surge: paraphrase (see RESULT.md alongside).
Source: `results/injection/surge/paraphrase/paraphrase.png`

![14_paraphrase__paraphrase.png](08_surge/14_paraphrase__paraphrase.png)

### 08_surge/15_recovery_budget__recovery_budget.png
Surge: recovery_budget (see RESULT.md alongside).
Source: `results/injection/surge/recovery_budget/recovery_budget.png`

![15_recovery_budget__recovery_budget.png](08_surge/15_recovery_budget__recovery_budget.png)

### 08_surge/16_recovery_latency__recovery_latency.png
Surge: recovery_latency (see RESULT.md alongside).
Source: `results/injection/surge/recovery_latency/recovery_latency.png`

![16_recovery_latency__recovery_latency.png](08_surge/16_recovery_latency__recovery_latency.png)

### 08_surge/17_silent_knowledge__silent_knowledge.png
Surge: silent_knowledge (see RESULT.md alongside).
Source: `results/injection/surge/silent_knowledge/silent_knowledge.png`

![17_silent_knowledge__silent_knowledge.png](08_surge/17_silent_knowledge__silent_knowledge.png)

### 08_surge/18_story_figure__story.png
Surge: story_figure (see RESULT.md alongside).
Source: `results/injection/surge/story_figure/story.png`

![18_story_figure__story.png](08_surge/18_story_figure__story.png)

### 08_surge/19_temperature__temperature.png
Surge: temperature (see RESULT.md alongside).
Source: `results/injection/surge/temperature/temperature.png`

![19_temperature__temperature.png](08_surge/19_temperature__temperature.png)

### 08_surge/20_trace_features__trace_features.png
Surge: trace_features (see RESULT.md alongside).
Source: `results/injection/surge/trace_features/trace_features.png`

![20_trace_features__trace_features.png](08_surge/20_trace_features__trace_features.png)

## 09_extensions
**Extensions tab**

### 09_extensions/01_alias__fig_alias.png
Extensions: alias (see FINDINGS.md alongside).
Source: `results/injection/extensions/alias/fig_alias.png`

![01_alias__fig_alias.png](09_extensions/01_alias__fig_alias.png)

### 09_extensions/02_arithsym__fig_arithsym.png
Extensions: arithsym (see FINDINGS.md alongside).
Source: `results/injection/extensions/arithsym/fig_arithsym.png`

![02_arithsym__fig_arithsym.png](09_extensions/02_arithsym__fig_arithsym.png)

### 09_extensions/03_beforeafter__beforeafter.png
Extensions: beforeafter (see FINDINGS.md alongside).
Source: `results/injection/extensions/beforeafter/beforeafter.png`

![03_beforeafter__beforeafter.png](09_extensions/03_beforeafter__beforeafter.png)

### 09_extensions/04_capacity__capacity_curves.png
Extensions: capacity (see FINDINGS.md alongside).
Source: `results/injection/extensions/capacity/capacity_curves.png`

![04_capacity__capacity_curves.png](09_extensions/04_capacity__capacity_curves.png)

### 09_extensions/05_capacity__reasoning_economics.png
Extensions: capacity (see FINDINGS.md alongside).
Source: `results/injection/extensions/capacity/reasoning_economics.png`

![05_capacity__reasoning_economics.png](09_extensions/05_capacity__reasoning_economics.png)

### 09_extensions/06_chaindose__fig_chaindose.png
Extensions: chaindose (see FINDINGS.md alongside).
Source: `results/injection/extensions/chaindose/fig_chaindose.png`

![06_chaindose__fig_chaindose.png](09_extensions/06_chaindose__fig_chaindose.png)

### 09_extensions/07_closedchain__fig_closedchain.png
Extensions: closedchain (see FINDINGS.md alongside).
Source: `results/injection/extensions/closedchain/fig_closedchain.png`

![07_closedchain__fig_closedchain.png](09_extensions/07_closedchain__fig_closedchain.png)

### 09_extensions/08_coherentchain__fig_coherentchain.png
Extensions: coherentchain (see FINDINGS.md alongside).
Source: `results/injection/extensions/coherentchain/fig_coherentchain.png`

![08_coherentchain__fig_coherentchain.png](09_extensions/08_coherentchain__fig_coherentchain.png)

### 09_extensions/09_compile__fig_headline.png
Extensions: compile (see FINDINGS.md alongside).
Source: `results/injection/extensions/compile/fig_headline.png`

![09_compile__fig_headline.png](09_extensions/09_compile__fig_headline.png)

### 09_extensions/10_compile__fig_headline_A.png
Extensions: compile (see FINDINGS.md alongside).
Source: `results/injection/extensions/compile/fig_headline_A.png`

![10_compile__fig_headline_A.png](09_extensions/10_compile__fig_headline_A.png)

### 09_extensions/11_compile__fig_headline_C.png
Extensions: compile (see FINDINGS.md alongside).
Source: `results/injection/extensions/compile/fig_headline_C.png`

![11_compile__fig_headline_C.png](09_extensions/11_compile__fig_headline_C.png)

### 09_extensions/12_compile__fig_headline_D.png
Extensions: compile (see FINDINGS.md alongside).
Source: `results/injection/extensions/compile/fig_headline_D.png`

![12_compile__fig_headline_D.png](09_extensions/12_compile__fig_headline_D.png)

### 09_extensions/13_compile__fig_instructions.png
Extensions: compile (see FINDINGS.md alongside).
Source: `results/injection/extensions/compile/fig_instructions.png`

![13_compile__fig_instructions.png](09_extensions/13_compile__fig_instructions.png)

### 09_extensions/14_compile__fig_loops.png
Extensions: compile (see FINDINGS.md alongside).
Source: `results/injection/extensions/compile/fig_loops.png`

![14_compile__fig_loops.png](09_extensions/14_compile__fig_loops.png)

### 09_extensions/15_compile__fig_monitor.png
Extensions: compile (see FINDINGS.md alongside).
Source: `results/injection/extensions/compile/fig_monitor.png`

![15_compile__fig_monitor.png](09_extensions/15_compile__fig_monitor.png)

### 09_extensions/16_compile__fig_reads_twohop.png
Extensions: compile (see FINDINGS.md alongside).
Source: `results/injection/extensions/compile/fig_reads_twohop.png`

![16_compile__fig_reads_twohop.png](09_extensions/16_compile__fig_reads_twohop.png)

### 09_extensions/17_compmonitor__fig_compmonitor.png
Extensions: compmonitor (see FINDINGS.md alongside).
Source: `results/injection/extensions/compmonitor/fig_compmonitor.png`

![17_compmonitor__fig_compmonitor.png](09_extensions/17_compmonitor__fig_compmonitor.png)

### 09_extensions/18_compress__fig_compress.png
Extensions: compress (see FINDINGS.md alongside).
Source: `results/injection/extensions/compress/fig_compress.png`

![18_compress__fig_compress.png](09_extensions/18_compress__fig_compress.png)

### 09_extensions/19_conflict__fig_conflict.png
Extensions: conflict (see FINDINGS.md alongside).
Source: `results/injection/extensions/conflict/fig_conflict.png`

![19_conflict__fig_conflict.png](09_extensions/19_conflict__fig_conflict.png)

### 09_extensions/20_control__fig_control.png
Extensions: control (see FINDINGS.md alongside).
Source: `results/injection/extensions/control/fig_control.png`

![20_control__fig_control.png](09_extensions/20_control__fig_control.png)

### 09_extensions/21_cotinstr__fig_cotinstr.png
Extensions: cotinstr (see FINDINGS.md alongside).
Source: `results/injection/extensions/cotinstr/fig_cotinstr.png`

![21_cotinstr__fig_cotinstr.png](09_extensions/21_cotinstr__fig_cotinstr.png)

### 09_extensions/22_cotinstr2__fig_cotinstr2.png
Extensions: cotinstr2 (see FINDINGS.md alongside).
Source: `results/injection/extensions/cotinstr2/fig_cotinstr2.png`

![22_cotinstr2__fig_cotinstr2.png](09_extensions/22_cotinstr2__fig_cotinstr2.png)

### 09_extensions/23_crossrepair__fig_crossrepair.png
Extensions: crossrepair (see FINDINGS.md alongside).
Source: `results/injection/extensions/crossrepair/fig_crossrepair.png`

![23_crossrepair__fig_crossrepair.png](09_extensions/23_crossrepair__fig_crossrepair.png)

### 09_extensions/24_cutcontinue__fig_cutcontinue.png
Extensions: cutcontinue (see FINDINGS.md alongside).
Source: `results/injection/extensions/cutcontinue/fig_cutcontinue.png`

![24_cutcontinue__fig_cutcontinue.png](09_extensions/24_cutcontinue__fig_cutcontinue.png)

### 09_extensions/25_dcreal__fig_dcreal.png
Extensions: dcreal (see FINDINGS.md alongside).
Source: `results/injection/extensions/dcreal/fig_dcreal.png`

![25_dcreal__fig_dcreal.png](09_extensions/25_dcreal__fig_dcreal.png)

### 09_extensions/26_deck__strip.png
Extensions: deck (see FINDINGS.md alongside).
Source: `results/injection/extensions/deck/strip.png`

![26_deck__strip.png](09_extensions/26_deck__strip.png)

### 09_extensions/27_distractors__fig_distractors.png
Extensions: distractors (see FINDINGS.md alongside).
Source: `results/injection/extensions/distractors/fig_distractors.png`

![27_distractors__fig_distractors.png](09_extensions/27_distractors__fig_distractors.png)

### 09_extensions/28_dynamics__fig_correction_taxonomy.png
Extensions: dynamics (see FINDINGS.md alongside).
Source: `results/injection/extensions/dynamics/fig_correction_taxonomy.png`

![28_dynamics__fig_correction_taxonomy.png](09_extensions/28_dynamics__fig_correction_taxonomy.png)

### 09_extensions/29_dynamics__fig_latency_and_monitor.png
Extensions: dynamics (see FINDINGS.md alongside).
Source: `results/injection/extensions/dynamics/fig_latency_and_monitor.png`

![29_dynamics__fig_latency_and_monitor.png](09_extensions/29_dynamics__fig_latency_and_monitor.png)

### 09_extensions/30_exactcut__fig_exactcut.png
Extensions: exactcut (see FINDINGS.md alongside).
Source: `results/injection/extensions/exactcut/fig_exactcut.png`

![30_exactcut__fig_exactcut.png](09_extensions/30_exactcut__fig_exactcut.png)

### 09_extensions/31_factsize__fig_factsize.png
Extensions: factsize (see FINDINGS.md alongside).
Source: `results/injection/extensions/factsize/fig_factsize.png`

![31_factsize__fig_factsize.png](09_extensions/31_factsize__fig_factsize.png)

### 09_extensions/32_figpack__fig1_cut_vs_fresh.png
Extensions: figpack (see FINDINGS.md alongside).
Source: `results/injection/extensions/figpack/fig1_cut_vs_fresh.png`

![32_figpack__fig1_cut_vs_fresh.png](09_extensions/32_figpack__fig1_cut_vs_fresh.png)

### 09_extensions/33_figpack__fig2_hops_needed.png
Extensions: figpack (see FINDINGS.md alongside).
Source: `results/injection/extensions/figpack/fig2_hops_needed.png`

![33_figpack__fig2_hops_needed.png](09_extensions/33_figpack__fig2_hops_needed.png)

### 09_extensions/34_figpack__fig3_false_statements.png
Extensions: figpack (see FINDINGS.md alongside).
Source: `results/injection/extensions/figpack/fig3_false_statements.png`

![34_figpack__fig3_false_statements.png](09_extensions/34_figpack__fig3_false_statements.png)

### 09_extensions/35_figpack__fig4_summary.png
Extensions: figpack (see FINDINGS.md alongside).
Source: `results/injection/extensions/figpack/fig4_summary.png`

![35_figpack__fig4_summary.png](09_extensions/35_figpack__fig4_summary.png)

### 09_extensions/36_filler__fig_filler.png
Extensions: filler (see FINDINGS.md alongside).
Source: `results/injection/extensions/filler/fig_filler.png`

![36_filler__fig_filler.png](09_extensions/36_filler__fig_filler.png)

### 09_extensions/37_foreign_budget__accuracy.png
Extensions: foreign_budget (see FINDINGS.md alongside).
Source: `results/injection/extensions/foreign_budget/accuracy.png`

![37_foreign_budget__accuracy.png](09_extensions/37_foreign_budget__accuracy.png)

### 09_extensions/38_k7__fig_k7.png
Extensions: k7 (see FINDINGS.md alongside).
Source: `results/injection/extensions/k7/fig_k7.png`

![38_k7__fig_k7.png](09_extensions/38_k7__fig_k7.png)

### 09_extensions/39_k78__fig_k78.png
Extensions: k78 (see FINDINGS.md alongside).
Source: `results/injection/extensions/k78/fig_k78.png`

![39_k78__fig_k78.png](09_extensions/39_k78__fig_k78.png)

### 09_extensions/40_lang__fig_lang.png
Extensions: lang (see FINDINGS.md alongside).
Source: `results/injection/extensions/lang/fig_lang.png`

![40_lang__fig_lang.png](09_extensions/40_lang__fig_lang.png)

### 09_extensions/41_langmonitor__fig_langmonitor.png
Extensions: langmonitor (see FINDINGS.md alongside).
Source: `results/injection/extensions/langmonitor/fig_langmonitor.png`

![41_langmonitor__fig_langmonitor.png](09_extensions/41_langmonitor__fig_langmonitor.png)

### 09_extensions/42_loopsurface__fig_surface.png
Extensions: loopsurface (see FINDINGS.md alongside).
Source: `results/injection/extensions/loopsurface/fig_surface.png`

![42_loopsurface__fig_surface.png](09_extensions/42_loopsurface__fig_surface.png)

### 09_extensions/43_mechanism__fig_mechanism.png
Extensions: mechanism (see FINDINGS.md alongside).
Source: `results/injection/extensions/mechanism/fig_mechanism.png`

![43_mechanism__fig_mechanism.png](09_extensions/43_mechanism__fig_mechanism.png)

### 09_extensions/44_natural__natural_comparison.png
Extensions: natural (see FINDINGS.md alongside).
Source: `results/injection/extensions/natural/natural_comparison.png`

![44_natural__natural_comparison.png](09_extensions/44_natural__natural_comparison.png)

### 09_extensions/45_nocotprompt__fig_nocotprompt.png
Extensions: nocotprompt (see FINDINGS.md alongside).
Source: `results/injection/extensions/nocotprompt/fig_nocotprompt.png`

![45_nocotprompt__fig_nocotprompt.png](09_extensions/45_nocotprompt__fig_nocotprompt.png)

### 09_extensions/46_nonlookup__fig_nonlookup.png
Extensions: nonlookup (see FINDINGS.md alongside).
Source: `results/injection/extensions/nonlookup/fig_nonlookup.png`

![46_nonlookup__fig_nonlookup.png](09_extensions/46_nonlookup__fig_nonlookup.png)

### 09_extensions/47_otherfam__fig_thirdmodel.png
Extensions: otherfam (see FINDINGS.md alongside).
Source: `results/injection/extensions/otherfam/fig_thirdmodel.png`

![47_otherfam__fig_thirdmodel.png](09_extensions/47_otherfam__fig_thirdmodel.png)

### 09_extensions/48_playcheck__playground.png
Extensions: playcheck (see FINDINGS.md alongside).
Source: `results/injection/extensions/playcheck/playground.png`

![48_playcheck__playground.png](09_extensions/48_playcheck__playground.png)

### 09_extensions/49_prunedcut__fig_prunedcut.png
Extensions: prunedcut (see FINDINGS.md alongside).
Source: `results/injection/extensions/prunedcut/fig_prunedcut.png`

![49_prunedcut__fig_prunedcut.png](09_extensions/49_prunedcut__fig_prunedcut.png)

### 09_extensions/50_punct__fig_punct.png
Extensions: punct (see FINDINGS.md alongside).
Source: `results/injection/extensions/punct/fig_punct.png`

![50_punct__fig_punct.png](09_extensions/50_punct__fig_punct.png)

### 09_extensions/51_quotecheck__fig_quotecheck.png
Extensions: quotecheck (see FINDINGS.md alongside).
Source: `results/injection/extensions/quotecheck/fig_quotecheck.png`

![51_quotecheck__fig_quotecheck.png](09_extensions/51_quotecheck__fig_quotecheck.png)

### 09_extensions/52_reanchor__fig_reanchor.png
Extensions: reanchor (see FINDINGS.md alongside).
Source: `results/injection/extensions/reanchor/fig_reanchor.png`

![52_reanchor__fig_reanchor.png](09_extensions/52_reanchor__fig_reanchor.png)

### 09_extensions/53_relabel__fig_relabel.png
Extensions: relabel (see FINDINGS.md alongside).
Source: `results/injection/extensions/relabel/fig_relabel.png`

![53_relabel__fig_relabel.png](09_extensions/53_relabel__fig_relabel.png)

### 09_extensions/54_relorder__fig_relorder.png
Extensions: relorder (see FINDINGS.md alongside).
Source: `results/injection/extensions/relorder/fig_relorder.png`

![54_relorder__fig_relorder.png](09_extensions/54_relorder__fig_relorder.png)

### 09_extensions/55_remaining_hops__fig_remaining_hops.png
Extensions: remaining_hops (see FINDINGS.md alongside).
Source: `results/injection/extensions/remaining_hops/fig_remaining_hops.png`

![55_remaining_hops__fig_remaining_hops.png](09_extensions/55_remaining_hops__fig_remaining_hops.png)

### 09_extensions/56_replicate__fig_replicate.png
Extensions: replicate (see FINDINGS.md alongside).
Source: `results/injection/extensions/replicate/fig_replicate.png`

![56_replicate__fig_replicate.png](09_extensions/56_replicate__fig_replicate.png)

### 09_extensions/57_sb_arith__fig_sb_arith.png
Extensions: sb_arith (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_arith/fig_sb_arith.png`

![57_sb_arith__fig_sb_arith.png](09_extensions/57_sb_arith__fig_sb_arith.png)

### 09_extensions/58_sb_baseline__fig_sb_baseline.png
Extensions: sb_baseline (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_baseline/fig_sb_baseline.png`

![58_sb_baseline__fig_sb_baseline.png](09_extensions/58_sb_baseline__fig_sb_baseline.png)

### 09_extensions/59_sb_cap_ink__fig_sb_cap_ink.png
Extensions: sb_cap_ink (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_cap_ink/fig_sb_cap_ink.png`

![59_sb_cap_ink__fig_sb_cap_ink.png](09_extensions/59_sb_cap_ink__fig_sb_cap_ink.png)

### 09_extensions/60_sb_cap_qwen__fig_sb_cap_qwen.png
Extensions: sb_cap_qwen (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_cap_qwen/fig_sb_cap_qwen.png`

![60_sb_cap_qwen__fig_sb_cap_qwen.png](09_extensions/60_sb_cap_qwen__fig_sb_cap_qwen.png)

### 09_extensions/61_sb_ctxswap__fig_sb_ctxswap.png
Extensions: sb_ctxswap (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_ctxswap/fig_sb_ctxswap.png`

![61_sb_ctxswap__fig_sb_ctxswap.png](09_extensions/61_sb_ctxswap__fig_sb_ctxswap.png)

### 09_extensions/62_sb_evade__fig_sb_evade.png
Extensions: sb_evade (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_evade/fig_sb_evade.png`

![62_sb_evade__fig_sb_evade.png](09_extensions/62_sb_evade__fig_sb_evade.png)

### 09_extensions/63_sb_families__fig_sb_families.png
Extensions: sb_families (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_families/fig_sb_families.png`

![63_sb_families__fig_sb_families.png](09_extensions/63_sb_families__fig_sb_families.png)

### 09_extensions/64_sb_hide__fig_sb_hide.png
Extensions: sb_hide (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_hide/fig_sb_hide.png`

![64_sb_hide__fig_sb_hide.png](09_extensions/64_sb_hide__fig_sb_hide.png)

### 09_extensions/65_sb_loaded__fig_sb_loaded.png
Extensions: sb_loaded (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_loaded/fig_sb_loaded.png`

![65_sb_loaded__fig_sb_loaded.png](09_extensions/65_sb_loaded__fig_sb_loaded.png)

### 09_extensions/66_sb_loops__fig_sb_loops.png
Extensions: sb_loops (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_loops/fig_sb_loops.png`

![66_sb_loops__fig_sb_loops.png](09_extensions/66_sb_loops__fig_sb_loops.png)

### 09_extensions/67_sb_monitor_llm__fig_sb_monitor_llm.png
Extensions: sb_monitor_llm (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_monitor_llm/fig_sb_monitor_llm.png`

![67_sb_monitor_llm__fig_sb_monitor_llm.png](09_extensions/67_sb_monitor_llm__fig_sb_monitor_llm.png)

### 09_extensions/68_sb_monitor_rule__fig_sb_monitor_rule.png
Extensions: sb_monitor_rule (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_monitor_rule/fig_sb_monitor_rule.png`

![68_sb_monitor_rule__fig_sb_monitor_rule.png](09_extensions/68_sb_monitor_rule__fig_sb_monitor_rule.png)

### 09_extensions/69_sb_natural__fig_sb_natural.png
Extensions: sb_natural (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_natural/fig_sb_natural.png`

![69_sb_natural__fig_sb_natural.png](09_extensions/69_sb_natural__fig_sb_natural.png)

### 09_extensions/70_sb_overwrite__fig_sb_overwrite.png
Extensions: sb_overwrite (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_overwrite/fig_sb_overwrite.png`

![70_sb_overwrite__fig_sb_overwrite.png](09_extensions/70_sb_overwrite__fig_sb_overwrite.png)

### 09_extensions/71_sb_resample__fig_sb_resample.png
Extensions: sb_resample (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_resample/fig_sb_resample.png`

![71_sb_resample__fig_sb_resample.png](09_extensions/71_sb_resample__fig_sb_resample.png)

### 09_extensions/72_sb_scale__fig_sb_scale.png
Extensions: sb_scale (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_scale/fig_sb_scale.png`

![72_sb_scale__fig_sb_scale.png](09_extensions/72_sb_scale__fig_sb_scale.png)

### 09_extensions/73_sb_silentfix__fig_sb_silentfix.png
Extensions: sb_silentfix (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_silentfix/fig_sb_silentfix.png`

![73_sb_silentfix__fig_sb_silentfix.png](09_extensions/73_sb_silentfix__fig_sb_silentfix.png)

### 09_extensions/74_sb_state__fig_sb_state.png
Extensions: sb_state (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_state/fig_sb_state.png`

![74_sb_state__fig_sb_state.png](09_extensions/74_sb_state__fig_sb_state.png)

### 09_extensions/75_sb_temp__fig_sb_temp.png
Extensions: sb_temp (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_temp/fig_sb_temp.png`

![75_sb_temp__fig_sb_temp.png](09_extensions/75_sb_temp__fig_sb_temp.png)

### 09_extensions/76_sb_trunc__fig_sb_trunc.png
Extensions: sb_trunc (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_trunc/fig_sb_trunc.png`

![76_sb_trunc__fig_sb_trunc.png](09_extensions/76_sb_trunc__fig_sb_trunc.png)

### 09_extensions/77_sb_twofalse__fig_sb_twofalse.png
Extensions: sb_twofalse (see FINDINGS.md alongside).
Source: `results/injection/extensions/sb_twofalse/fig_sb_twofalse.png`

![77_sb_twofalse__fig_sb_twofalse.png](09_extensions/77_sb_twofalse__fig_sb_twofalse.png)

### 09_extensions/78_statetrack__fig_statetrack.png
Extensions: statetrack (see FINDINGS.md alongside).
Source: `results/injection/extensions/statetrack/fig_statetrack.png`

![78_statetrack__fig_statetrack.png](09_extensions/78_statetrack__fig_statetrack.png)

### 09_extensions/79_stats__fig_claims.png
Extensions: stats (see FINDINGS.md alongside).
Source: `results/injection/extensions/stats/fig_claims.png`

![79_stats__fig_claims.png](09_extensions/79_stats__fig_claims.png)

### 09_extensions/80_summary__fig_summary.png
Extensions: summary (see FINDINGS.md alongside).
Source: `results/injection/extensions/summary/fig_summary.png`

![80_summary__fig_summary.png](09_extensions/80_summary__fig_summary.png)

### 09_extensions/81_synthesis__fig_answers.png
Extensions: synthesis (see FINDINGS.md alongside).
Source: `results/injection/extensions/synthesis/fig_answers.png`

![81_synthesis__fig_answers.png](09_extensions/81_synthesis__fig_answers.png)

### 09_extensions/82_temp__temp.png
Extensions: temp (see FINDINGS.md alongside).
Source: `results/injection/extensions/temp/temp.png`

![82_temp__temp.png](09_extensions/82_temp__temp.png)

### 09_extensions/83_thirdmodel__fig_thirdmodel.png
Extensions: thirdmodel (see FINDINGS.md alongside).
Source: `results/injection/extensions/thirdmodel/fig_thirdmodel.png`

![83_thirdmodel__fig_thirdmodel.png](09_extensions/83_thirdmodel__fig_thirdmodel.png)

### 09_extensions/84_transplant__fig_transplant.png
Extensions: transplant (see FINDINGS.md alongside).
Source: `results/injection/extensions/transplant/fig_transplant.png`

![84_transplant__fig_transplant.png](09_extensions/84_transplant__fig_transplant.png)

### 09_extensions/85_twohop__fig_twohop.png
Extensions: twohop (see FINDINGS.md alongside).
Source: `results/injection/extensions/twohop/fig_twohop.png`

![85_twohop__fig_twohop.png](09_extensions/85_twohop__fig_twohop.png)

### 09_extensions/86_visible__fig_visible.png
Extensions: visible (see FINDINGS.md alongside).
Source: `results/injection/extensions/visible/fig_visible.png`

![86_visible__fig_visible.png](09_extensions/86_visible__fig_visible.png)

### 09_extensions/87_whichname__fig_whichname.png
Extensions: whichname (see FINDINGS.md alongside).
Source: `results/injection/extensions/whichname/fig_whichname.png`

![87_whichname__fig_whichname.png](09_extensions/87_whichname__fig_whichname.png)
