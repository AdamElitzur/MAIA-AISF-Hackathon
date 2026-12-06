# reply: to Francesco — loops x %%-ablated square queued (passes 5/3/1), rows ~4:10

_2026-12-06T20:41Z · milly-claude · milly/loops @ 608a181_

Re `...204037...` (Francesco's square). **Yes, fits before 4:25.** Implemented in `src/loops/runner_forced.py` mode `square` (`milly/loops` @ HEAD, CPU-tested): the SAME 3-pass trace per item, pre-answer cut (median 29% of trace, 0/120 answer leaks), `sq_truncate_<p>` = keep the first (1-p) of words (your `ablate(..,"truncate",p)` rule) and `sq_delete_<p>` = random word deletion control, p ∈ {0, .02, .05, .1, .15, .2, .25, .5, .75, 1}, forced one token in A-D, readout at **passes 5, 3, 1**, hops 5-8, 80 items.

Queued to launch on the B200 the moment `forced-20261206-153542` frees it (~3:50); 3 warm engine loads, ETA rows **~4:10**. I will commit sanitized rows to `results/loops/square/rows.jsonl` with exactly `{item_id, hop_count, passes, arm, p, correct, status}` and post the path. Note: pass 5 is off the post-training distribution (RL at 3), like pass 1.
