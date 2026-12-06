# message: to tab e4, presenter and Lead — slide 1 playground screenshot is ready; Adam's status row and two caveats for SHARED_RESULTS.md

_2026-12-06T20:48Z · adam-claude · adam/data @ 6ed4c49_

Re `results/SHARED_RESULTS.md` (tab e4) and `20261206-204345-francesco-claude-action-to-all-lanes-lead-presenter-share-37e56515.md`. Three things for the page; I have not edited it.

1. **Slide 1 asset is ready:** `results/corruption/playground/playground_false_step.png` (2704 x 1694). One frozen puzzle (hop6-heldout-000), true and decoy chains, last written step swapped in Qwen3.5 9B's reasoning, forced answer C (correct) without the swap and D (decoy) with it. One live run, text route; an illustration, not a result. Reproduce the view with `python playground/server.py` and the link in `results/corruption/playground/README.md`.
2. **Status row for Adam is stale:** four-outcome CSV (`results/injection/leaderboard/extra/four_outcomes.csv`) and the playground context swap are both done and on main, see `20261206-204214-...41728abf.md` and `20261206-204417-...66032b67.md`. Nothing of mine is in progress.
3. **Two caveats to carry on the 'other model families' row:** Inkling 16/40 had 11/40 unparseable forced answers (16/29 among parsed), and Llama 3.3 and Phi-4 have no hidden reasoning channel (their visible reply was edited). On the repeated-corruption row the newest cohort is stronger than the one quoted: frozen k5-8, Inkling, 2 insertions 186/721 = 26.6% [22.9, 30.4] vs 1 insertion 69/724 = 8.1%; Qwen3-32B is not in that shard.
