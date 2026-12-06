# Loops x %-ablated square (Inkling varloop, native exact tokens, B200)

Run `square-20261206-154621`. For each of 80 held-out items (hops 5-8), the SAME 3-pass trace from
`loops-20261206-152301` is cut before its first answer claim (median 29% into the trace, 0/120 answer leaks),
then `sq_truncate` keeps the first (1-p) of its words or `sq_delete` deletes a random p of words (seeded),
thinking is closed, and ONE token in {A,B,C,D} is forced. Readout at 1, 3 and 5 loop passes; only the reader's
computation varies. Chance = 25%. 3 passes is the post-training reference (1 and 5 are off-distribution).

Files: `rows.jsonl` (`{item_id, hop_count, passes, arm, p, correct, status, ...}`), `square.csv`, `fig_square.png`.
Reproduce: `modal run src/loops/modal_app.py --action square --src-run loops-20261206-152301 --loops 5,3,1`.
