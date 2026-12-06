# Sample figures F2a–F2c

Rebuild all three from committed rows with no model calls: `git fetch origin && python3 -m src.eval.plot_sample_f2`. The script reads `origin/main` with `git show`, recounts the rows and computes 95% Wilson intervals. Each figure is saved as PNG (dpi 200) and PDF.

## F2a. Cross-model transfer of ablated reasoning (pilot)

- **Path:** `f2a_cross_model_transfer.png` / `.pdf`
- **Caption:** With 64 tokens to continue, a Qwen3-32B reader gets 12/12 from Inkling's written reasoning even with its last 25% deleted (3/12 at 0 tokens). With no prefix it gets 4/12. This is a pilot with n=12.
- **Data:** `results/injection/extensions/foreign_budget/rows.jsonl` on origin/main. The source is commit 4e0b8f9, "lead: measure bounded transfer of ablated reasoning across models", run `foreign-budget-inkling-qwen-20261206`, board note `collab/log/20261206-212415-alan-codex-finding-…-9c76ecc1.md`. There are 168 cells, 12 items at k=6–8, and 167 parsed. The one parse failure (Inkling random25, budget 0) is excluded, so that cell is 6/11. Counts match the run README.
- **Caveat:** The 64-token continuation names the gold entity in 11/12 intact-Inkling cells, so the forced answer can copy a conclusion the continuation wrote. The test covers decoded text, not hidden representations.

## F2b. Repeated corruption

- **Path:** `f2b_repeated_corruption.png` / `.pdf`
- **Caption:** After two insertions of the false step, Inkling 2 Mini follows the decoy in 240/1,036 rows (23.2%), up from 102/1,036 (9.8%) after one. Qwen3-32B goes from 18/350 (5.1%) to 23/347 (6.6%). Controls are 1/3,621 across all puzzle sets.
- **Data:** `results/corruption/repeated/repeated.csv` on origin/main (Adam; final at 4:25 p.m. EST). The figure shows the frozen held-out set at 5–8 hops: 198 Inkling puzzles and 81 Qwen puzzles, which are not matched. The control is summed over all 8 model × set cells at 0 insertions.
- **Caveat:** Wilson intervals treat rows as independent, but rows share puzzles. The README's per-puzzle bootstrap is wider (Inkling, 2 insertions: per-puzzle 23.9% [20.9, 27.0]). A second insertion is made only when the model restores the true step.

## F2c. Accuracy with no chain of thought vs hop count

- **Path:** `f2c_nocot_vs_hops.png` / `.pdf`
- **Caption:** With no written reasoning, both models are at the 25% guessing rate by 7 hops: Qwen3-32B 8/30, then 7/30 at k=8; Inkling 6/30 and 6/30. With CoT, both get 30/30 at every k from 1 to 8.
- **Data:** `results/injection/extensions/capacity/per_trace.csv` on origin/main (Francesco tab B, `src.cot.ext.capacity`). The synthetic sets are shared_or for k=1–5 and hard for k=6–8, with 30 items per k per model. Immediate (no CoT) and full CoT are in the same file, so CoT is overlaid. The counts match `accuracy_by_k.csv` and hub 1955.
- **Note on the deck wording:** CORRECTIONS #9 says "chance from 6 hops (Qwen) and 7 hops (Inkling)". On this set, Qwen's Wilson interval already includes 25% at k=5 (10/30, [19, 51]%), and at k=6 it is 12/30 (40%, [25, 58]%). Inkling's interval first includes 25% at k=7. The title therefore says "by 7 hops" for both models.
