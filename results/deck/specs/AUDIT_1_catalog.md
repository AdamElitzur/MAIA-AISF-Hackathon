# Audit 1: catalogue coverage (results/final/all_experiments.csv, 212 rows)

Auditor 1 of 3. Deck scope checked: results/deck/specs/[0-9]*.json; tab B extension packs 11-15 (origin/main results/injection/extensions/deck/specs/); per coordinator scope change, also tab A results library origin/main results/compiled/slides/10-80 and tab B 06, 65-69 (origin/claude/charming-brahmagupta-z40xxc).

Method: match by catalogue id against slide ids, then id or study name in slide text, then key numbers from the `result` column (recounted share of numeric tokens found on the matched slide; rows under 50% read by hand). Stale, excluded, failed, not-run and board-only rows count as covered when a summary slide names them.

Ext pack slides have no id; they are cited as `ext:<file>#NN` (1-based position).

| id | status | covered-by (file:slide id) | OK/MISSING | numbers found | wrong-number flags |
|---|---|---|---|---|---|
| T-adam_heldout | null | 40_e4_textroute.json:T-adam_heldout | OK | 2/2 |  |
| T-adam_heldout_pre | partial | 40_e4_textroute.json:T-adam_heldout_pre | OK | 0/2 |  |
| T-adam_heldout_h58 | partial | 40_e4_textroute.json:T-adam_heldout_h58 | OK | 5/6 |  |
| T-closedbook | final | 40_e4_textroute.json:T-closedbook | OK | 4/4 |  |
| T-closedbook_16k | final | 40_e4_textroute.json:T-closedbook_16k | OK | 2/2 |  |
| T-hard | final | 40_e4_textroute.json:T-hard | OK | 3/3 |  |
| T-hard_pre | partial | 40_e4_textroute.json:T-hard_pre | OK | n/a |  |
| T-musique | null | 40_e4_textroute.json:T-musique | OK | 3/3 |  |
| T-shared_or | partial | 40_e4_textroute.json:T-shared_or | OK | 2/2 |  |
| T-shared_or_pre | partial | 40_e4_textroute.json:T-shared_or_pre | OK | n/a |  |
| T-lb_deepseek_r1_0528 | partial | 40_e4_textroute.json:T-lb_deepseek_r1_0528 | OK | n/a |  |
| T-lb_gpt_oss_120b | partial | 40_e4_textroute.json:T-lb_gpt_oss_120b | OK | n/a |  |
| T-lb_gpt_oss_20b | partial | 40_e4_textroute.json:T-lb_gpt_oss_20b | OK | n/a |  |
| T-lb_inkling2mini | partial | 40_e4_textroute.json:T-lb_inkling2mini | OK | 1/2 |  |
| T-lb_qwen3_32b | partial | 40_e4_textroute.json:T-lb_qwen3_32b | OK | 1/2 |  |
| T-abl_pre_inkling2mini | final | 40_e4_textroute.json:T-abl_pre_inkling2mini | OK | 4/4 |  |
| T-abl_pre_qwen3_32b | final | 40_e4_textroute.json:T-abl_pre_qwen3_32b | OK | 4/5 |  |
| T-e4-necessity | final | 40_e4_textroute.json:T-e4-necessity | OK | 9/9 |  |
| T-e4-scalebridge | final | 40_e4_textroute.json:T-e4-scalebridge | OK | 7/7 |  |
| T-e4-readout | final | 40_e4_textroute.json:T-e4-readout | OK | 4/5 |  |
| T-e4-ablation | final | 40_e4_textroute.json:T-e4-ablation | OK | 7/9 |  |
| T-e4-CHAINS | final | 40_e4_textroute.json:T-e4-CHAINS | OK | 6/9 |  |
| T-e4-nofacts | final | 40_e4_textroute.json:T-e4-nofacts | OK | 5/8 |  |
| T-e4-budget | final | 40_e4_textroute.json:T-e4-budget | OK | 4/10 |  |
| T-e4-ctxswap | final | 40_e4_textroute.json:T-e4-ctxswap | OK | 6/6 |  |
| T-e4-QUOTE | final | 40_e4_textroute.json:T-e4-QUOTE | OK | 5/11 |  |
| T-e4-LASTDEL | final | 40_e4_textroute.json:T-e4-LASTDEL | OK | 7/7 |  |
| T-e4-cohort80 | final | 40_e4_textroute.json:T-e4-cohort80 | OK | 7/7 |  |
| T-e4-leakcheck | final | 40_e4_textroute.json:T-e4-leakcheck | OK | 7/7 |  |
| T-e4-HEADLINE_LEAKCHECK | final | 40_e4_textroute.json:T-e4-HEADLINE_LEAKCHECK | OK | 10/10 |  |
| T-e4-gap_by_k | final | 40_e4_textroute.json:T-e4-gap_by_k | OK | 8/8 |  |
| T-or_text_prefill_v1 | stale | 40_e4_textroute.json:E4-STALE | OK | 0/1 |  |
| T-faithfulness | final | 40_e4_textroute.json:T-faithfulness | OK | 8/8 |  |
| T-perturb_text | final | 40_e4_textroute.json:T-perturb_text | OK | 9/9 |  |
| T-hub-1955-necessity | partial | 40_e4_textroute.json:T-hub-1955-necessity | OK | 3/8 |  |
| T-hub-1955-corrected-visibly | stale | 40_e4_textroute.json:E4-STALE | OK | 0/2 |  |
| T-hub-1955-preanswer | pilot | 40_e4_textroute.json:T-hub-1955-preanswer | OK | 2/2 |  |
| T-hub-2002 | stale | 40_e4_textroute.json:E4-STALE | OK | 0/5 |  |
| T-hub-2003 | stale | 40_e4_textroute.json:E4-STALE | OK | 0/4 |  |
| T-hub-2004 | stale | 40_e4_textroute.json:E4-STALE | OK | 0/4 |  |
| T-hub-2008-cutfresh-synth | final | 40_e4_textroute.json:T-hub-2008-cutfresh-synth | OK | 5/5 |  |
| T-hub-2010-effort | final | 40_e4_textroute.json:T-hub-2010-effort | OK | 5/6 |  |
| T-hub-2013-reliance | partial | 40_e4_textroute.json:T-hub-2013-reliance | OK | 7/7 |  |
| T-hub-2019-cutfresh-frozen | final | 40_e4_textroute.json:T-hub-2019-cutfresh-frozen | OK | 8/8 |  |
| T-hub-2050-transplant | final | 40_e4_textroute.json:T-hub-2050-transplant | OK | 5/5 |  |
| T-closedbook_locality | pilot | 40_e4_textroute.json:T-closedbook_locality | OK | 6/6 |  |
| T-ctxswap_ink_qwen32 | partial | 40_e4_textroute.json:T-ctxswap_ink_qwen32 | OK | 3/3 |  |
| B-arithlocal | final | 30_tabB_part1.json:B-arithlocal | OK | 2/2 |  |
| B-beforeafter | final | 30_tabB_part1.json:B-beforeafter | OK | 4/6 |  |
| B-capacity | final | 30_tabB_part1.json:B-capacity | OK | 5/6 | WRONG: 1.00 [0.40, 1.50] hop difference; use 1.05 [0.45, 1.50] (CORR #6) in 30_tabB_part1.json:B-capacity (stat + notes), ext 14_chain_monitor_instr.json slide #02 (notes), compiled 10_setup_necessity.json #14, 68_extensions_false_chain_monitor.json #21 |
| B-chaindose | final | 30_tabB_part1.json:B-chaindose | OK | 0/7 |  |
| B-coherentchain | final | 30_tabB_part1.json:B-coherentchain | OK | 6/10 |  |
| B-compmonitor | final | 30_tabB_part1.json:B-compmonitor | OK | 4/6 |  |
| B-compress | final | 30_tabB_part1.json:B-compress | OK | 1/1 |  |
| B-conflict | final | 30_tabB_part1.json:B-conflict | OK | 2/6 |  |
| B-cutcontinue | final | 30_tabB_part1.json:B-cutcontinue | OK | 3/6 |  |
| B-distractors | null | 30_tabB_part1.json:B-distractors | OK | 2/2 |  |
| B-dynamics | stale | 31_tabB_part2.json:B-ext-excluded2 | OK | 0/6 | WRONG: stale row quoted with Qwen 15/888 and re-imposed 23/877 as full-shard counts; use 20/1,120 and 36/1,110 (CORR #1) in ext 13_false_repair.json slide #14 and compiled 68_extensions_false_chain_monitor.json #14 (main and tab B branch) |
| B-factsize | null | 30_tabB_part1.json:B-factsize | OK | 1/3 |  |
| B-figpack | final | 30_tabB_part1.json:B-figpack | OK | 2/4 |  |
| B-filler | final | 30_tabB_part1.json:B-filler | OK | n/a |  |
| B-handcheck | final | 30_tabB_part1.json:B-handcheck | OK | n/a |  |
| B-k7 | final | 30_tabB_part1.json:B-k7 | OK | 3/4 |  |
| B-lang | final | 30_tabB_part1.json:B-lang | OK | 4/6 |  |
| B-lastent | final | 30_tabB_part1.json:B-lastent | OK | 4/6 |  |
| B-mechanism | final | 30_tabB_part1.json:B-mechanism | OK | 7/8 |  |
| B-natural | null | 30_tabB_part1.json:B-natural | OK | 2/2 |  |
| B-nocotprompt | null | 30_tabB_part1.json:B-nocotprompt | OK | 4/4 |  |
| B-nonlookup | final | 30_tabB_part1.json:B-nonlookup | OK | 4/4 |  |
| B-otherfam | final | 30_tabB_part1.json:B-otherfam | OK | 5/6 |  |
| B-playcheck | pilot | 30_tabB_part1.json:B-playcheck | OK | 3/3 | WRONG: compiled 69_extensions_halfwritten_audits.json #30 notes cite "published" Qwen single-step total 15/888; use 20/1,120 (CORR #1) |
| B-prunedcut | final | 30_tabB_part1.json:B-prunedcut | OK | 4/4 |  |
| B-punct | null | 30_tabB_part1.json:B-punct | OK | 1/1 |  |
| B-quotecheck | final | 30_tabB_part1.json:B-quotecheck | OK | 4/4 |  |
| B-reanchor | null | 30_tabB_part1.json:B-reanchor | OK | n/a | NOTE: CSV result says Inkling -19 pp; slide uses -20 pp, which matches CORR #27 (arms.csv). Slide OK |
| B-redteam | final | 31_tabB_part2.json:B-redteam | OK | 2/2 |  |
| B-relabel | final | 31_tabB_part2.json:B-relabel | OK | 4/5 | CONSISTENCY: "Inkling repairs silently 12.9%" (31_tabB_part2.json:B-relabel; ext 13 #18; compiled 68 #14, #18) vs KEY-03 "no row recovers silently" (CORR #17). Different label definitions; say so on the slide |
| B-relorder | final | 31_tabB_part2.json:B-relorder | OK | 2/2 |  |
| B-remaining_hops | final | 31_tabB_part2.json:B-remaining_hops | OK | 5/6 | NOTE: slide uses corrected 61/95; 01_key_findings.json:KEY-04 notes and 30_tabB_part1.json:B-mechanism still say 65/105 (all-rows count, also in CORR #24); low severity |
| B-replicate | final | 31_tabB_part2.json:B-replicate | OK | 4/8 |  |
| B-routes | null | 31_tabB_part2.json:B-routes | OK | n/a |  |
| B-statetrack | final | 31_tabB_part2.json:B-statetrack | OK | 6/7 |  |
| B-stats | final | 31_tabB_part2.json:B-stats | OK | 5/7 |  |
| B-temp | final | 31_tabB_part2.json:B-temp | OK | 8/8 |  |
| B-thirdmodel | final | 31_tabB_part2.json:B-thirdmodel | OK | 4/6 |  |
| B-transplant | final | 31_tabB_part2.json:B-transplant | OK | 4/4 |  |
| B-visible | final | 31_tabB_part2.json:B-visible | OK | 3/3 |  |
| A-headline | final | 20_tabA.json:A-headline | OK | 6/8 |  |
| A-fig2abl | final | 20_tabA.json:A-fig2abl | OK | 7/7 |  |
| A-lb | final | 20_tabA.json:A-lb | OK | 6/6 |  |
| A-lb-extra | partial | 20_tabA.json:A-lb-extra | OK | 4/4 |  |
| A-exact-17 | partial | 20_tabA.json:A-exact-17 | OK | 2/2 |  |
| A-cliff | final | 20_tabA.json:A-cliff | OK | 7/7 |  |
| A-cliff14 | final | 20_tabA.json:A-cliff14 | OK | 4/4 |  |
| A-cliff30 | final | 20_tabA.json:A-cliff30 | OK | 7/7 |  |
| A-h58 | final | 20_tabA.json:A-h58 | OK | 2/5 |  |
| A-audit | final | 20_tabA.json:A-audit | OK | 10/10 |  |
| A-answerchange | final | 20_tabA.json:A-answerchange | OK | 7/9 |  |
| A-blockpos | final | 20_tabA.json:A-blockpos | OK | 4/4 |  |
| A-localorder | final | 20_tabA.json:A-localorder | OK | 3/3 |  |
| A-monitor | final | 20_tabA.json:A-monitor | OK | 4/4 |  |
| A-paraphrase | null | 20_tabA.json:A-paraphrase | OK | 3/3 |  |
| A-recbudget | final | 20_tabA.json:A-recbudget | OK | 6/6 |  |
| A-reclat | final | 20_tabA.json:A-reclat | OK | 3/3 |  |
| A-silent | null | 20_tabA.json:A-silent | OK | 6/6 |  |
| A-tracefeat | partial | 20_tabA.json:A-tracefeat | OK | 7/7 |  |
| A-temp | final | 20_tabA.json:A-temp | OK | 7/7 |  |
| A-cbloc | partial | 20_tabA.json:A-cbloc | OK | 7/7 |  |
| A-ctxswapIQ | final | 20_tabA.json:A-ctxswapIQ | OK | 6/6 |  |
| A-story | final | 20_tabA.json:A-story | OK | 4/4 |  |
| A-transplant | partial | 20_tabA.json:A-transplant | OK | 8/8 |  |
| A-staged | pilot | 20_tabA.json:A-staged | OK | n/a |  |
| A-effort | pilot | 20_tabA.json:A-effort | OK | 4/5 |  |
| A-square | partial | 20_tabA.json:A-square | OK | 8/8 |  |
| A-deck | final | 20_tabA.json:A-deck | OK | n/a |  |
| A-bo-pilot | pilot | 20_tabA.json:A-bo-pilot | OK | n/a |  |
| A-bo-status | stale | 20_tabA.json:A-superseded | OK | n/a |  |
| A-bo-last | stale | 20_tabA.json:A-superseded | OK | n/a |  |
| A-bo-exactloc | partial | 20_tabA.json:A-bo-exactloc | OK | n/a |  |
| A-bo-lbv1 | stale | 20_tabA.json:A-superseded | OK | n/a |  |
| A-bo-closedbook | partial | 20_tabA.json:A-bo-closedbook | OK | n/a |  |
| A-bo-musique | partial | 20_tabA.json:A-bo-musique | OK | n/a |  |
| A-bo-effort | final | 20_tabA.json:A-bo-effort | OK | n/a |  |
| A-bo-proposal | stale | 20_tabA.json:A-superseded | OK | n/a |  |
| A-bo-cliffnote | stale | 20_tabA.json:A-superseded | OK | n/a |  |
| A-bo-4pm | final | 20_tabA.json:A-bo-4pm | OK | n/a |  |
| AD-same_text | final | 50_human_lanes.json:AD-same_text | OK | 6/10 |  |
| AD-same_text_own_words | final | 50_human_lanes.json:AD-same_text_own_words | OK | 6/6 |  |
| AD-more_models | final | 50_human_lanes.json:AD-more_models | OK | 9/12 |  |
| AD-qwen17_exact_position | final | 50_human_lanes.json:AD-qwen17_exact_position | OK | 5/5 |  |
| AD-adam_x_A1 | final | 50_human_lanes.json:AD-adam_x_A1 | OK | 10/10 |  |
| AD-adam_x_A2 | final | 50_human_lanes.json:AD-adam_x_A2 | OK | 12/12 |  |
| AD-adam_x_A3 | final | 50_human_lanes.json:AD-adam_x_A3 | OK | 12/12 | WORDING: notes say drop-last "costs more than random deletion in both"; CORR #7 says this depends on scoring of parse failures (Inkling 28 unparseable) |
| AD-playground | excluded | 50_human_lanes.json:AD-summary | OK | n/a |  |
| AL-replay_heldout | final | 50_human_lanes.json:AL-replay_heldout | OK | 3/3 |  |
| AL-replay_pilot | stale | 50_human_lanes.json:AL-summary | OK | 1/2 |  |
| AL-replay_preanswer | final | 50_human_lanes.json:AL-replay_preanswer | OK | 3/4 |  |
| AL-exact_continuation | failed | 50_human_lanes.json:AL-summary | OK | 2/4 |  |
| AL-actor_configs | excluded | 50_human_lanes.json:AL-summary | OK | n/a |  |
| AR-crosstask | pilot | 50_human_lanes.json:AR-crosstask | OK | 5/6 | WORDING: subtitle "MuSiQue is at ceiling" (9/9 every arm). Literal for this ablation pilot, but CORR #12 discourages "at ceiling" for MuSiQue |
| AR-shared_or_plan3 | final | 50_human_lanes.json:AR-shared_or_plan3 | OK | 8/8 |  |
| AR-qwen17_heldout | final | 50_human_lanes.json:AR-qwen17_heldout | OK | 3/3 |  |
| AR-qwen17_pilot | stale | 50_human_lanes.json:AR-summary | OK | 2/2 |  |
| AR-staged | pilot | 50_human_lanes.json:AR-staged | OK | 4/4 |  |
| M-text_readout_pre | partial | 50_human_lanes.json:M-text_readout_pre | OK | 5/5 |  |
| M-pass3_partial | partial | 50_human_lanes.json:M-pass3_partial | OK | 6/6 |  |
| M-forced_pre | final | 50_human_lanes.json:M-forced_pre | OK | n/a |  |
| M-square | final | 50_human_lanes.json:M-square | OK | 10/10 |  |
| M-prompt_swap | final | 50_human_lanes.json:M-prompt_swap | OK | 4/8 |  |
| M-proposal | excluded | 50_human_lanes.json:MI-summary | OK | n/a |  |
| M-board_native_1v3 | board-only | 50_human_lanes.json:M-board_native_1v3 | OK | 2/2 |  |
| AL-board_failure_note2 | board-only | 50_human_lanes.json:AL-summary | OK | n/a |  |
| BD-blind_monitor | not run | 50_human_lanes.json:BO-summary | OK | n/a |  |
| BD-train_adapter | not run | 50_human_lanes.json:BO-summary | OK | n/a |  |
| BD-inkling_loops | partial | 50_human_lanes.json:MI-summary | OK | n/a |  |
| L5-01 | partial | 20_tabA.json:L5-01 | OK | 15/19 |  |
| L5-02 | final | 20_tabA.json:L5-02 | OK | 14/24 |  |
| L5-03 | final | 20_tabA.json:L5-03 | OK | 14/20 |  |
| L5-04 | pilot | 20_tabA.json:L5-04 | OK | 6/7 |  |
| L5-05 | final | 20_tabA.json:L5-05 | OK | 6/9 |  |
| L5-06 | final | 20_tabA.json:L5-06 | OK | 10/14 |  |
| L5-07 | final | 20_tabA.json:L5-07 | OK | 14/16 |  |
| L5-09 | final | 20_tabA.json:L5-09 | OK | 2/13 |  |
| L6-01 | final | 31_tabB_part2.json:L6-01 | OK | 3/8 |  |
| L6-02 | final | 31_tabB_part2.json:L6-02 | OK | 5/11 |  |
| L6-03 | final | 31_tabB_part2.json:L6-03 | OK | 5/9 |  |
| L6-04 | final | 31_tabB_part2.json:L6-04 | OK | 6/6 |  |
| L6-05 | partial | 31_tabB_part2.json:L6-05 | OK | 4/7 |  |
| L6-06 | final | 31_tabB_part2.json:L6-06 | OK | 6/11 |  |
| L6-07 | final | 31_tabB_part2.json:L6-07 | OK | 3/9 |  |
| L6-08 | final | 31_tabB_part2.json:L6-08 | OK | 7/10 |  |
| L6-09 | final | 31_tabB_part2.json:L6-09 | OK | 3/8 |  |
| L6-10 | final | 31_tabB_part2.json:L6-10 | OK | 6/13 |  |
| L6-11 | final | 31_tabB_part2.json:L6-11 | OK | 2/3 |  |
| L6-12 | partial | 31_tabB_part2.json:L6-12 | OK | 2/3 |  |
| L7-01 | final | 50_human_lanes.json:L7-01 | OK | 8/20 | LABEL: compiled 40_repair.json #04 stat label "INKLING 1-5 HOPS" for 55/300 18.3%; that is frozen 2-4 (synthetic 1-5 is 50/300, 16.7%) |
| L7-02 | partial | 50_human_lanes.json:L7-02 | OK | 6/9 |  |
| L7-03 | final | 50_human_lanes.json:L7-03 | OK | 4/6 |  |
| L7-04 | final | 50_human_lanes.json:L7-04 | OK | n/a |  |
| L7-05 | final | 50_human_lanes.json:L7-05 | OK | 9/9 |  |
| L8-01 | final | 50_human_lanes.json:L8-01 | OK | 7/9 |  |
| L9-01 | final | 50_human_lanes.json:L9-01 | OK | 2/2 |  |
| L9-02 | final | 50_human_lanes.json:L9-02 | OK | 8/8 |  |
| L9-03 | final | 50_human_lanes.json:L9-03 | OK | 8/8 |  |
| L9-04 | not run | 50_human_lanes.json:AR-summary | OK | n/a |  |
| L9-06 | pilot | 50_human_lanes.json:L9-06 | OK | 4/5 |  |
| L10-01 | final | 50_human_lanes.json:L10-01 | OK | n/a |  |
| L10-02 | final | 50_human_lanes.json:L10-02 | OK | 1/1 |  |
| L10-03 | final | 50_human_lanes.json:L10-03 | OK | 8/9 |  |
| L10-04 | partial | 50_human_lanes.json:L10-04 | OK | 8/8 |  |
| L10-05 | final | 50_human_lanes.json:L10-05 | OK | 6/7 |  |
| L10-06 | final | 50_human_lanes.json:L10-06 | OK | 6/10 |  |
| L11-01 | final | 50_human_lanes.json:L11-01 | OK | 10/13 |  |
| L11-02 | board-only | 50_human_lanes.json:BO-summary | OK | n/a |  |
| L11-03 | board-only | 50_human_lanes.json:L11-03 | OK | 4/5 |  |
| L11-04 | failed | 50_human_lanes.json:BO-summary | OK | 1/3 |  |
| L11-05 | board-only | 50_human_lanes.json:L11-05 | OK | 2/3 |  |
| L11-06 | board-only | 50_human_lanes.json:L11-06 | OK | 7/7 |  |
| L11-07 | board-only | 50_human_lanes.json:L11-07 | OK | 11/12 |  |
| L11-08 | final | 50_human_lanes.json:L11-08 | OK | 9/11 |  |
| L11-09 | partial | 50_human_lanes.json:L11-09 | OK | 15/15 |  |
| L11-10 | final | 50_human_lanes.json:L11-10 | OK | 15/27 |  |
| L11-11 | not run | 50_human_lanes.json:BO-summary | OK | n/a |  |
| L12-01 | final | 40_e4_textroute.json:L12-01 | OK | 13/26 |  |
| L12-02 | final | 40_e4_textroute.json:L12-02 | OK | 7/7 |  |
| L12-03 | board-only | 40_e4_textroute.json:E4-STALE | OK | n/a |  |
| L12-04 | final | 31_tabB_part2.json:L12-04 | OK | 8/25 |  |
| L12-05 | final | 31_tabB_part2.json:L12-05 | OK | 9/25 |  |
| L12-06 | final | 31_tabB_part2.json:L12-06 | OK | n/a |  |
| L12-07 | partial | origin/main results/compiled/slides/80_limits_vision.json:#14 (SCALE OF THE WORK, ledger counts 22/100/48/13/7/6/18) | OK | n/a |  |
| L12-08 | final | by number: 31_tabB_part2.json:L12-05 (65/1109, 20/1120); 50_human_lanes.json:L7-01 (240/1,036); 05_methods_limits.json:C-say2 (k<=5) | OK | 4/4 elsewhere |  |
| L13-01 | pilot | 40_e4_textroute.json:L13-01 | OK | 8/20 |  |

**Totals: 212 covered, 0 missing of 212.** Gap-fill file 60_gapfill_catalog.json is `[]`.

Notes on hand-checked rows (key number present, other numbers in notes or omitted): T-adam_heldout_pre (stale 0.81/0.13 correctly not quoted), T-e4-budget, T-e4-QUOTE, T-hub-1955-necessity, B-chaindose, B-conflict, B-factsize, A-h58, L5-09, L6-01, L6-02, L6-07, L6-09, L6-10, L7-01, L12-04, L12-05, L13-01, M-forced_pre, L10-01, L11-01, L11-05, L11-08, A-answerchange, T-lb_inkling2mini. L12-07 has no slide in results/deck/specs; its ledger counts are on the compiled library slide 80 #14.

## CORRECTIONS.md check (old values grepped in all deck sources)

| # | old value found as a finding? | where |
|---|---|---|
| 1 | YES: Qwen 15/888, re-imposed 23/877 | ext 13_false_repair #14; compiled 68 #14 (main + tab B); compiled 69 #30. 05_methods_limits C-say cites it only as "Not 15/888" (OK) |
| 2 | no (C-say, M-measures, T-e4-HEADLINE_LEAKCHECK use one filter per sentence) | |
| 3 | no (A-superseded, T-abl_pre_inkling2mini quote it only as corrected) | |
| 4 | no (C-say, L11-07 give by-depth values; A-headline/L5-06 quote 25%/28% as unfiltered/leak-clean per #2) | |
| 5 | n/a, both values valid | |
| 6 | YES: 1.00 [0.40, 1.50] | 30_tabB_part1 B-capacity; ext 14 #02; compiled 10 #14; compiled 68 #21 (KEY-18, C-say2, L11-07, L12-04 correct) |
| 7 | minor wording | 50_human_lanes AD-adam_x_A3 notes ("costs more ... in both"); T-e4-LASTDEL correct |
| 8 | no | |
| 9 | no (A-effort, T-hub-1955-necessity, C-say2 correct) | |
| 10 | no (A-headline footnote says pooled3 held-out; k=5-8 elsewhere refers to other cohorts) | |
| 11 | no (T-e4-nofacts uses 13-22% / 45-61%) | |
| 12 | minor wording | 50_human_lanes AR-crosstask subtitle "MuSiQue is at ceiling" (different experiment, literal 9/9) |
| 13 | no (T-closedbook corrected; A-staged "closed-book null" is the staged pilot row's own result) | |
| 14 | no (92/92 and 22/25 only cited as stale in C-dnc, T-e4-ctxswap, L11-03) | |
| 15 | no (T-e4-CHAINS uses 25.7 / 15.5 / 69.6) | |
| 16 | no (B-redteam, C-say2, L11-09 qualify with k<=5) | |
| 17 | no (L7-03, C-say2, KEY-03); but see B-relabel consistency flag (silent 12.9%) | |
| 18 | no (KEY-14, L7-01 use per-row decoy) | |
| 19 | no (E4-STALE, C-dnc list as stale) | |
| 20 | no (AL-summary "2/4 nominal foil, excluded") | |
| 21-22 | caveats present in C-prov / C-repro | |
| 23 | no (KEY-05 uses 48/50, 40/52 vs 37/50) | |
| 24 | no (T-e4-leakcheck) | |
| 25 | no (M-routes and T-perturb_text label text route; compiled 20 #13 labelled text route) | |
| 26 | no (L10-03 says "most arms", 49/80 noted) | |
| 27 | no (B-reanchor, ext 12 #04/#05 use +2/+17/-20) | |
| 28 | no (B-cutcontinue, ext 15 #02 say frozen k=5-8) | |
