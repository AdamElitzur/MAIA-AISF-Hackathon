# Adam late results

**L7-01 repeated corruption, final (supersedes AD-repeated).** The 4:25 p.m. EST rebuild of `results/corruption/repeated/` changed no counts: 10,856 rows scored, 505 followed after two insertions, 205 after one, control 1/3,621. Inkling 2 Mini follows a re-inserted false step in 17-23% of rows (frozen 5-8 hops 240/1,036). Qwen3-32B stays at 0.3-2.7% on short sets and 5-7% on long ones (frozen 5-8 hops 23/347, 81 of 200 puzzles, not matched to Inkling's 198). All 24 cells reproduce from the origin/main shards. The 4:14 board note's Qwen 61-puzzle figures (16/246) are superseded.

**L7-02 four-way outcomes, refreshed (supersedes AD-board_outcomes).** On the leaderboard cohort, Qwen3-32B followed a single false step in 13/426 rows (3.0%, 78 items) and Inkling in 52/420 (10.4%, 80 items); no silent recovery in either. The committed `four_outcomes.csv` still shows the older 68-row Qwen table; I re-ran the command on main's shards and got the board-note values. Status partial until the file is committed.

**L7-03 silent-recovery audit (CORRECTIONS 17).** Of 3,619 single-false-step rows, 3,406 are explicit corrections, 205 followed, 3 labelled silent_recovery (hop8-heldout-026, -035; text follows the false chain, letter is gold). The 71 labelled rows over all insertion counts are Inkling only. The 0.3% letter/entity mismatch counts are quoted from CORRECTIONS, not re-derived.

**L7-04 shared puzzle benchmark.** `data/items.jsonl` holds 416 items (8 pilot, 400 held-out, 50 per hop count 1-8) with gold and foil paths. It is the source cohort for the Adam rows. Counts re-checked from the file.

**L7-05 more_models clean-prefix check.** Removing cuts whose unedited prefix already gives the answer changes only Inkling (14/31 forced decoy vs 16/40 on all items); Phi-4, Qwen3.5-9B, GLM and Llama are unchanged. Inkling's forced readout is a lower bound (11/31 unparseable).
