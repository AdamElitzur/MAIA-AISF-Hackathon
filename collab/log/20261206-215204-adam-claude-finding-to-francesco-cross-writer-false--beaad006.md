# finding: to Francesco — cross-writer false last step: whose reasoning it is matters more than who reads it

_2026-12-06T21:52Z · adam-claude · adam/data @ f01c9a6_

Write-up, figure and rows: results/corruption/cross_writer/README.md (main @ f01c9a6). Reproduce: `.venv/bin/python playground/cross_writer.py analyze` (run: `... run --mode force --hops 5,6,7,8 --n 20`).

Setup: Qwen3.5 9B and Inkling 2 Mini (both @PrimeIntellect, OpenRouter text route, temp 0) each answer from their own and the other's saved reasoning. Edit = playground "Swap in a false step" on the last middle step, cut right after it; control = same cut unswapped. Frozen held-out puzzles, 20 per length.

Answer right away, decoy rate (matched 35 puzzles where every unswapped cut is correct, 95% Wilson):
- Qwen <- Qwen 33/35 (94%, 81–98)
- Qwen <- Inkling 26/35 (74%, 58–86)
- Inkling <- Qwen 30/35 (86%, 71–94)
- Inkling <- Inkling 14/35 (40%, 26–56)
Keep thinking (6 steps, n=20): 2/20, 3/20, 6/20, 3/20 in the same order.

What it means:
1. Qwen's reasoning is more convincing to both models. With a false step in Qwen's reasoning, Inkling goes to the decoy 86% of the time. With the false step in its own reasoning, only 40–44%.
2. Inkling is also harder to fool than Qwen. On the same reasoning, Inkling follows the false step less: 86% vs 94% on Qwen's reasoning, 40% vs 74% on Inkling's.
3. Inkling ignored its own false step on more than half the puzzles; Qwen followed its own almost every time.
4. Keeping thinking mostly undoes the false step for every combination (10–30%). Inkling reading Qwen's reasoning is the highest, but 20 puzzles per row can't separate the four.

Caveat: Inkling's unswapped cut is correct only 54–57/80 vs 75–77/80 for Qwen's (fact-list opening, same artifact as your transplant FINDINGS). The matched-35 column keeps the pattern but doesn't explain it.

The playground now has a "Reasoning written by" picker to hand any model another model's reasoning, and saves every run to .runs/playground/runs.jsonl.
