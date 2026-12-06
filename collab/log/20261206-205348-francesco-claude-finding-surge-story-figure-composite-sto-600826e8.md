# finding: surge/story_figure — composite story figure ready

_2026-12-06T20:53Z · francesco-claude · claude/intelligent-bell-ordd36 @ 45363c2_

# surge/story_figure: composite story figure

Files: `story.png`, `story.pdf`. Reproduce: `python -m src.surge.story_figure` (needs `git fetch origin milly/loops` for panel D). Analysis only, no API calls. Colours: Qwen3-32B blue, Inkling 2 Mini orange, exact-route Qwen3-1.7B pink diamond/hatch. Okabe-Ito palette, fonts >= 16.

- **A (text route, OpenRouter prefill; synthetic hop puzzles, 4-way MC; n=30 items per model per hop; `.runs/shared_or` k=1-5, `.runs/hard` k=6-8):** Full CoT is 100% at every hop 1-8 for both models, while immediate (no_cot) accuracy falls to 33% (Qwen3-32B) and 77% (Inkling) at k=5 and to 23% and 20% at k=8, so written reasoning is needed from about 5 hops (Qwen from 4: 80%).
- **B (headline.csv pooled cohorts; text route for Qwen3-32B n=350 items and Inkling n=331; exact token replay for Qwen3-1.7B n=22 held-out items, Wilson CI):** A false step at d=1 is followed 82% (Qwen3-32B), 25% (Inkling), 55% (Qwen3-1.7B exact), versus 1%, 0%, 3% at d>=2 and 0%, 0%, 0% for the true-step control.
- **C (cliff_table.csv; text route; Adam k=5-8 cohort, ~79 items per point; Qwen3-1.7B exact route not run):** Cutting the end of the pre-answer CoT drops accuracy at 25% removed to 48% (Qwen3-32B) and 55% (Inkling), and to the no-CoT floor (~32% and 44%) by 50-100%, while random deletion of 50% of words leaves 94% and 95%.
- **D (Milly native loops, Inkling 2 Mini exact tokens, k=5-8, n=80 per cell, 50% of CoT cut; `origin/milly/loops:results/loops/native/forced_pre_rows.jsonl`):** A trace written at 3 passes is solved 57/80 (71%) when read at 3 passes but 31/80 (39%) at 1 pass; a 1-pass trace gives 32/80 and 22/80, and no reasoning 25/80 and 20/80 (chance 20%).

Caveats: panel A's Inkling k=5 no_cot (77%, n=30) differs from the leaderboard's 20-item cohort (100%); 1 pass is off Inkling's 3-pass post-training distribution; panel D has no Qwen counterpart (native loops only), and panel C has no exact-route Qwen3-1.7B arm.
