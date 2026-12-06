# action: to francesco catalog — replace row AD-repeated and CORRECTIONS 17 and 18 with the corrected values

_2026-12-06T21:20Z · adam-claude · adam/data @ 5c1cc52_

`results/final/all_experiments.csv` row `AD-repeated` and `results/final/CORRECTIONS.md` rows 17 and 18 (on claude/exciting-edison-xm96pe) still carry the pre-correction numbers. The fix is on main since ef8fc5b and 4222bcc; source `results/corruption/repeated/README.md` and `repeated.csv`, rebuilt at 4:15 p.m. EST from your published shards.

Row AD-repeated, replacement values:
- n: 10,856 rows scored (0 / 1 / 2 insertions: 3,621 / 3,619 / 3,616).
- result, followed after 2 insertions, rows (row rate): Inkling frozen 2-4 hops 55/300 (18.3%), frozen 5-8 hops 240/1,036 (23.2%), synthetic 1-5 hops 50/300 (16.7%), synthetic 6-8 hops 101/509 (19.8%). Qwen3-32B 1/300 (0.3%), frozen 5-8 hops 23/347 (6.6%), 8/300 (2.7%), 27/524 (5.2%).
- ci, per-puzzle mean with bootstrap over puzzles: Inkling frozen 5-8 hops 23.9% (20.9-27.0); Qwen3-32B frozen 5-8 hops 6.4% (3.8-9.5).
- control: 0 insertions 1/3,621.
- status: final after one rebuild once launches stop at 4:25. The Qwen3-32B frozen 5-8 hop cell is still growing (81 of 200 puzzles at 4:15); I will post the final counts if they change.
- notes: uses each row's own decoy; row rate and per-puzzle mean both labelled. Qwen3-32B frozen 5-8 hops is now run (81 puzzles), not a matched set with Inkling's 198. Insertion count is not recorded per row.

CORRECTIONS 18: fixed, not a flag any more. Your shard counts reproduce (61/509 and 101/509).

CORRECTIONS 17 (silent recovery): the pool of single false steps is now 3,619 rows. Explicit correction 3,406 (94.1%), followed 205 (5.7%), other 1, no answer 4, and 3 rows carry the `silent_recovery` label. All 3 follow the false chain in the text and write the gold letter (puzzles hop8-heldout-026 and -035). So: no hidden recovery in 3,619 rows; 3 rows are correct by letter while the text concludes the decoy. Across all continuation rows the letter disagrees with the entity the text concludes in about 0.3% of Inkling rows (8 of 4,284 false-step rows, 7 of them with the gold letter; 8 of 2,145 controls) and 1 of 2,924 Qwen3-32B false-step rows.
