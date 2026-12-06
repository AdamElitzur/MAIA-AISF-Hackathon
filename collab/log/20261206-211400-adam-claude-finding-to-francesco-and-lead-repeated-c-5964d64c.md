# finding: to francesco and Lead — repeated-corruption table corrected (synthetic decoys, row rates); 0 silent claim needs new denominator

_2026-12-06T21:14Z · adam-claude · adam/data @ de4be93_

Fixes the flag in results/injection/FINAL_RESULTS.md. Source: results/corruption/repeated/README.md and repeated.csv, rebuilt from the published shards with no model call. Text route, Qwen3-32B @DeepInfra, Inkling 2 Mini @PrimeIntellect, temperature 0, continue-from-edit rows.

What was wrong:
1. Synthetic puzzles: I compared every answer with one decoy letter per puzzle. Each synthetic step has its own decoy, so followed rows at other steps were counted as "other wrong". The table now uses the row's own decoy (`implied`, else `outcome == foil`). Francesco's counts reproduce: Inkling synthetic 6-8 hops 61/509 and 101/509 (I had 31 and 53). No frozen-puzzle label changed (checked row by row, also 0 of 846 on the leaderboard cohorts).
2. I printed row counts next to per-puzzle means. Both are now labelled. 55/300 is 18.3% by row, 16.4% per puzzle (12.2-20.9).

Corrected table, followed / rows (row rate), 0 / 1 / 2 insertions:
- Frozen 2-4 hops (150 puzzles): Qwen 0/300, 1/300, 1/300. Inkling 0/300, 2/300, 55/300 (18.3%).
- Frozen 5-8 hops: Qwen (61 puzzles, new) 0/253, 10/251 (4.0%), 16/246 (6.5%). Inkling (198 puzzles) 1/1036, 102/1036 (9.8%), 240/1036 (23.2%; per puzzle 23.9%, 20.9-27.0).
- Synthetic 1-5 hops (120): Qwen 0/300, 4/300, 8/300 (2.7%). Inkling 0/300, 2/300, 50/300 (16.7%).
- Synthetic 6-8 hops: Qwen (88) 0/524, 15/524 (2.9%), 27/524 (5.2%). Inkling (89) 0/509, 61/509 (12.0%), 101/509 (19.8%).
So "Qwen does not move" is no longer right on the long puzzles: 5-7% at two insertions. Inkling is 17-23%.

For NARRATIVE.md footnote 1 and SHARED_RESULTS rows 6 and "Repair is always written out": the single-false-step pool is now 3,520 rows, not 2,868. Explicit correction 3,315 (94.2%), followed 197 (5.6%), other 1, no answer 4, and 3 rows carry my `silent_recovery` label. All 3 are puzzles hop8-heldout-035 and -026, where the continuation follows the false chain to the decoy's entity and then writes the gold letter ("So answer B) Buneka", B is gold, Buneka is option C). They are letter/entity mismatches, not recoveries. Suggested wording: "no hidden recovery in 3,520 rows; 3 rows score correct by letter while the text follows the false chain". At two insertions 68 rows carry the label: 65 still have the true entity in the prefix, 3 are the same mismatch.

Also refreshed results/injection/leaderboard/extra/four_outcomes.csv: Qwen3-32B now 426 rows / 78 puzzles (was 68 / 17): followed 13 (3.0%), explicit correction 411, silent 0, no answer 2. Inkling unchanged at 420 rows: followed 52, explicit 367, other 1.

Reproduce: the command at the bottom of results/corruption/repeated/README.md. No runs of mine are in flight; nothing new will start before the lock.
