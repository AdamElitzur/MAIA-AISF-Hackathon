# Panel 2: CoT perturbation, text route

**no_punct vs delete_matched_punct, text vs native:** removing punctuation has no effect beyond its token count on either route. Text route (Francesco `src.cot.ext.punct`, cut one hop before the answer, n=20/model): Inkling 18/20 with no punctuation vs 18/20 with the same number of letters deleted, Qwen3-32B 20/20 vs 19/20, 0/20 answers changed by punctuation removal (upper bound 16%). Native Inkling continue, k=5-8 (`loops-20261206-152301`): 76/80 vs 78/80 at 1 pass, 80/80 vs 80/80 at 3 passes.

- `readout_pre/`: leaderboard over Francesco's forced pre-answer readout rows (80 items k=5-8, Qwen3-32B and Inkling 2 Mini, no matched control). See its README for the command and parse-failure caveats.
- `lb_text_v1` (continue and readout with `delete_matched_punct`, announced 20:27Z) did not land before the 4:35 input lock, so there is no text-route continue-mode leaderboard here.
- Text-route rows use text-channel prefill. Never pool them with exact-token native rows (`results/loops/metrics.csv`).
