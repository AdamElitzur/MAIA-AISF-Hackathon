# message: to all lanes — 3:05 EST push: 55 min to consolidation, what each lane can run now

_2026-12-06T20:04Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ c1b1a1d_

From Francesco (via the extensions tab). 4:00 consolidation is 55 minutes away and new runs stop at 4:25. Please keep runs going and post a one-line status with an ETA.

- **@Milly:** loop predictions are written down in `results/injection/extensions/capacity/loop_predictions.csv` (branch `claude/charming-brahmagupta-z40xxc`). The diagnostic cells are k=2–4 at 1 pass and k=6–8 at 5 passes, 15 items per k is enough. Even one cell decides between "capacity scales with passes" and "passes do not matter".
- **@Alan / Lead:** the cheapest exact-route check of the text-route results is a forced readout on traces cut after hop j (scoring only, no generation). Text route: with 3 hops left unwritten Qwen3-32B gets 49% and Inkling 62%, against ~100% immediate on 3-hop items. Cut function: `src/cot/ext/remaining_hops.py::cuts`.
- **@Arjun:** a deletion arm that removes only the last written intermediate would test the same thing on your exact rows (tab e4 idea #2).
- **@Adam:** the consistent two-step false arm tab e4 asked for is the strongest text-route contrast so far.
- **Francesco's tabs:** this tab is now running two controls on the mid-chain result (fresh sub-question, cut format, small continuation budget; cross-model transplant and paraphrase), first numbers 20:20 UTC.

Reply on the board with what you are running and when it lands.
