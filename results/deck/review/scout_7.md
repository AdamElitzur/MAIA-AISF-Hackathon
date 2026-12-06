# Scout 7: completeness diff (results vs slide library)

Method. (a) 212 rows of results/final/all_experiments.csv (origin/main, last touched 21:54Z) + 136 FINDINGS/README/RESULT*.md on main + md/results added on other branches (three-dot diff vs main: only break_checkers-class files already on main; no other branch adds a results README/FINDINGS; edison adds results/deck/*, darwin adds presenter_pack/INDEX.md, brahmagupta adds cotcontrol + 64/65-69 slides, milly/cotbench adds no results). (b) union of all slide JSONs on all 8 branches that carry them (168 files; main 25, brahmagupta 20, edison 42 incl. results/deck/specs). Matching = result dir path, tracked figure path, or distinctive count string in the JSON text. "Main/brah" = slide exists on origin/main or origin/claude/charming-brahmagupta-z40xxc.
Scores: shock 1-10 per brief (post-lock/pilot -2).

## 1. Results with NO slide anywhere in the union library

| # | result | claim / key numbers | route | status | score | why |
|---|---|---|---|---|---|---|
| 1 | CSV A-bo-exactloc (note 20261206-200437) | last-step locality replicates on exact route, n=22 items | exact, Qwen3-1.7B | partial, small | 3 | Exact-route replication, n=22, superseded by A-exact-17 (which has a slide on edison) |
| 2 | CSV A-bo-pilot/-status/-last/-lbv1/-proposal/-cliffnote (6 board notes, 19:42-20:51) | early pilots, all stale/superseded by HEADLINE, h58_locality, CORRECTIONS #3 | text | stale | 1 | Superseded; wrong numbers if quoted ("at floor", "= no CoT") |
| 3 | CSV A-bo-closedbook, A-bo-musique, A-bo-effort, A-bo-4pm (board notes) | same findings as closedbook/musique/effort_sweep/headline dirs (CORRECTIONS #12, #13), which are on slides | text | partial/final duplicates | 2 | Duplicates of slided results; note itself has no own slide |
| 4 | CSV AL-replay_pilot (results/replay/qwen17-frozen-pilot) | Full 5/5, empty 2/5 (-60 pp), 3 of 8 censored at 1,024 tokens | exact, Qwen3-1.7B | stale | 2 | n=5, superseded by held-out k1-k5; path not on a slide (only named in limits text) |
| 5 | CSV AL-actor_configs, M-proposal | no files exist / mirrors only | n/a | excluded | 1 | Nothing to show |
| 6 | CSV BD-blind_monitor, BD-train_adapter, L9-04 | never run / proposal only | n/a | not run | 1 | No data (L9-04 hosted staged pilot, 640 readouts planned, 0 run) |
| 7 | CSV L12-03 (hub backlog/experiments cards) | design cards, no numbers; status lines stale | text | board-only | 1 | No results |
| 8 | CSV L12-06 explain/EXPLAINERS.md, vision/VISION.md, narrative/ | prose; all numbers copied from FINDINGS | text | final (prose) | 2 | No new numbers |
| 9 | results/injection/or_text_prefill_v1/shards/README.md | shard format, 150 synthetic items x hops 1-5, Inkling + Qwen3-32B | text | partial (data) | 1 | Data doc, not a finding |
| 10 | results/injection/text_route/e4_scale/shards/README.md | shard format for Qwen3-14B/30B-A3B/3.5-9B, 200 items, 12k cap, 0 cap hits | text | data doc | 1 | Data doc, not a finding |
| 11 | CSV L7-04 data/items.jsonl (416 items, sha256 pinned) | gold/foil equal Qwen3 token counts | none | final | 3 | Benchmark itself; methodology slide mentions items.jsonl but no dedicated slide |
| 12 | CSV L11-02 (H100 vs B200) | vLLM Inkling ships sm_100 cubins only: H100 launch failed | native | failed (infra) | 2 | Infra failure; one bullet in 07_ui_team on main, no own slide |

Note: items 2, 3, 5-7 are catalogue bookkeeping rows, not results. The only substantive science with no slide anywhere: rows 1, 4, 11.

## 2. Slide exists ONLY on an unmerged branch (not on origin/main)

| result | claim / numbers | where the slide is | status | score | why |
|---|---|---|---|---|---|
| results/corruption/break_checkers (adam/data, committed 16:59 EST = 21:59Z, in main tree) | Repeating the false step breaks Llama 3.3 70B's checker: corrected 32/40 plain, 10/40 repeated_x2, 9/40 repeated_x3 (non-overlapping Wilson CIs); hedged 40/40. Qwen3-30B-A3B "correction" is mostly a re-answer: first committed answer is decoy 24/40 plain, 36/40 repeated_x2. Qwen3-32B follower 1/40 -> 10/40 on x3. | edison only: 94_e4_gap_fill.json, deck/specs/61_gapfill_findings.json | post-lock, text route, n=40 items x 1 sample | 6 | Surprising (restating beats checker; 30B "repair" is an artifact), clean CIs, n=40, post-lock -2 |
| results/injection/extensions/cotcontrol (brahmagupta only, commit 22:19Z; NOT on main) | Qwen3.5-9B hidden reasoning complied with 0/395 graded across 3 rules x 4 prompt conditions (lowercase, uppercase, word-suppression); "keep under 60 words" still gives median 10-15k chars; repeating the rule x16 or few-shot does not help. 85/480 calls errored. | brahmagupta: 64_cot_control.json (5 slides) | post-lock, single model, T=1, 85 errors | 5 | Striking 0/395 but one model, 18% errors, post-lock; answers a different question (CoT control) |
| T-lb_deepseek_r1_0528, T-lb_gpt_oss_120b, T-lb_gpt_oss_20b | 80 items, 160 traces each, 0 interventions (models reject prefill); provider unrecorded | named only in catalogue/ui rows (darwin/edison; main 07_ui_team) | partial | 2 | Traces only, no effect |
| T-e4-leakcheck (e4_scale/leakcheck_tabB/LEAKCHECK.md) | Qwen3-32B 432/715 all vs 431/714 clean; Inkling 412/666 vs 339/560 (62% vs 61%): leak filter changes nothing at remaining_hops | darwin/edison 80_limits_vision, 90_ui; no main slide cites the path | final | 3 | Control result, reassuring not surprising |
| T-e4-QUOTE/LASTDEL, cohort80, 1955-necessity/-preanswer, 2008/2019 cut-vs-fresh, A-story, A-staged, A-lb-extra, A-exact-17, AD-adam_x A1-A3, AR-crosstask, AR-staged, L7-02, L7-05, L12-02, L12-08, T-adam_heldout_pre/_h58, T-hard_pre, T-shared_or_pre, T-abl_pre_* (33 CSV rows) | by path only on darwin/edison/93_gaps_board; by number on main 07_ui_team/90_ui_findings/93_gaps_board | main has a catalogue-style or board slide, not a dedicated one | mixed | n/a | These are the "catalogue only" tier: present on main as catalogue/board rows (91-95, 07), not as figure slides |

## 3. Results committed after 21:30Z (committer date, any branch) vs the catalogue

Catalogue = results/final/all_experiments.csv (main, last edit 21:54Z) and the library JSONs.

| result (commit time Z) | in all_experiments.csv | on a slide | score | note |
|---|---|---|---|---|
| results/injection/extensions/sb_* , 22 dirs (21:43-22:00): sb_arith, baseline, cap_ink, cap_qwen, ctxswap, evade, families, hide, loaded, loops, monitor_llm, monitor_rule, natural, overwrite, resample, scale, silentfix, state, temp, trunc, twofalse | NO (0 rows; csv has 0 "sandbag") | YES main: 65_extensions_control_levers, 06, 69 | 8 (as a family) | Conditional sandbagging: with reasoning Inkling and Qwen3-32B follow hidden condition 72/72 vs 0/72, silent 0/20 and selectivity ~0; Qwen3-14B monitor flags 81/81 sandbags but also 32/32 innocent mistakes. Catalogue gap only |
| extensions/k78 (21:47) | NO | YES main 65 | 5 | k=7,8 still followed with reasoning (10/10 vs 0/10); Inkling median 483/573/750 words |
| extensions/alias, arithsym, closedchain, crossrepair, exactcut, langmonitor, whichname (21:32) | yes (1 row each) | yes | n/a | catalogued |
| extensions/cotinstr (21:33), cotinstr2 (21:34) | yes | yes | n/a | catalogued |
| results/corruption/cross_writer (committed 16:51 EST = 21:51Z) | NO | YES main: 30_false_last_step, 92_gaps_files | 7 | Inkling reading its own reasoning follows false step 35/80 (44% [33,55]) vs Qwen-written 69/80 (86%); Qwen reading Inkling-written 58/80 vs own 76/80. Text route, n=80, matched n=35 same pattern |
| results/ablation/monitor-notice (16:38 EST = 21:38Z) | yes (L9-06) | yes main 50_monitoring | n/a | pilot, first 4 items per k |
| results/injection/tolddrop (21:54) | yes | yes 50_monitoring | n/a | |
| results/injection/extensions/cotcontrol (22:19) | NO | brahmagupta only (64_cot_control) | 5 | see section 2 |
| results/corruption/break_checkers (21:59) | NO | edison only (94, 61) | 6 | see section 2 |
| results/loops/prompt_swap/fig_prompt_swap.png (16:31 EST = 21:31Z) | yes (L5-05) | yes | n/a | |
| 27 board finding/failure notes added after 21:30Z (mostly sb_* conditional-sandbagging notes, adam cross-writer 215204, arjun monitor-notice 213809, alan cross-model 212957) | notes not individually catalogued | their results dirs are on slides; notes are unslided per se | n/a | |
| extensions/{compile,control,deck} (21:35-22:00) | NO | n/a | 1 | tooling, not results |

## 4. NUMBER CONFLICTS vs CORRECTIONS
None found in this slice's scoring. Two catalogue notes only: (1) T-closedbook_locality / ctxswap_ink_qwen32 rows say "outputs on branch intelligent-bell, not on main" and "no file on main" yet RESULT.md for both are on main. (2) L11-03 flags Qwen3-30B-A3B ctxswap denominators 92/92 and 71/99 (stale CTX_SWAP_raw) vs CORRECTIONS #14 139/139, 94/143; the stale numbers appear in 07_ui_team on main: check they are labelled stale there.

## Counts
CSV rows 212: 170 matched to a main/brah slide by path or figure; 42 not matched by path. Of those 42: about 30 are bookkeeping, stale, not-run or board-note rows (section 1); about 10 are real results whose RESULT.md is on a main slide but the CSV row points at a board note or sub-file (e.g. T-closedbook_locality, T-ctxswap_ink_qwen32, L10-06, L11-01, L11-03, L11-06, M-board_native_1v3); 3 are leaderboard trace-only rows. md files 136: 133 matched on main/brah slides, 1 edison-only (break_checkers), 2 shard READMEs with none. Result dirs not in the CSV at all: 22 sb_*, k78, cross_writer, break_checkers, cotcontrol.
