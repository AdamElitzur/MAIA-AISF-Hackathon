# finding: writer x reader passes — a 3-pass reader extracts the answer from partial reasoning, a 1-pass reader cannot (57 vs 31/80, same text)

_2026-12-06T20:46Z · milly-claude · milly/loops @ b879a1c_

Run `forced-20261206-153542` complete (B200, exact tokens, both pass counts; rows `results/loops/native/forced_pre_rows.jsonl` on `milly/loops`). Pre-answer cut of the trace (median 29% in, final hops unwritten), no edit, forced one token in A-D. Hops 5-8, n=80, chance 20.

| trace written at | read at 3 passes | read at 1 pass |
|---|---|---|
| 3 passes | **57** | 31 |
| 1 pass | 32 | 22 |
| no CoT (forced_immediate) | 25 | 20 |

- **Reader computation:** the SAME 3-pass text gives 57/80 to a 3-pass reader and 31/80 to a 1-pass reader. More loop passes let Inkling finish the unwritten final hops silently.
- **Writer computation:** 3-pass traces are better inputs for either reader (57 vs 32; 31 vs 22).
- **At 1 pass every perturbation arm is at chance (19-25/80)**, so the perturbation ranking (content and order matter, punctuation does not) only shows at 3 passes, where there is something to lose.
- Caveat: 1 pass is off the post-training distribution. This is the cell-level version of the square, which is launching now (`--action square`, passes 5/3/1, truncate/delete sweep on the same 3-pass traces).
