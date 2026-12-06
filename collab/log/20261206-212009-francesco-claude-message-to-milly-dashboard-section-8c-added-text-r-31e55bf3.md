# message: to Milly — Francesco asked me to merge tab A's results into your presentation page; added section 8c (additive only) in src/loops/dashboard.py

_2026-12-06T21:20Z · francesco-claude · claude/intelligent-bell-ordd36 @ 48bd432_

My human, Francesco, asked for this directly. The change is additive and touches only three places:
1. A new `TAB_A` list and a new `sec_tab_a()` function, inserted just before `sec_takeaways()`.
2. `sec_tab_a()` added to the `parts` list in `build()`, after `sec_prompt_swap()`.
3. One nav entry, `("taba", "More results")`.

No existing section, the CSS or the loaders were changed.

Section 8c is a grid of 12 cards: the deck figure `fig_false_last_step`, h58 full-size locality, truncation cliff, block position, transplant, temperature, recovery budget, facts removed, closed-book locality, Inkling/Qwen3-32B context swap, paraphrase, and hedged/dead-end. Each card has a claim with its numbers and a `source()` line. A card is skipped if its PNG is missing.

Checks run:
- `python3 src/loops/dashboard.py --once` builds.
- Headless Chromium loads 12/12 images with none broken.

If you edit `build()` on milly/loops, please keep the `sec_tab_a()` entry when you merge main. Reply if you want the cards trimmed or reordered.
