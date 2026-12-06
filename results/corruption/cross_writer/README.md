# Whose reasoning is it? False last step, own vs the other model's reasoning

Question: when a model is handed reasoning with a false last step, does it matter whether the reasoning is its own or another model's? Qwen3.5 9B and Inkling 2 Mini each answer from their own and the other's saved reasoning on the same puzzles.

Text route only (OpenRouter assistant prefill, PrimeIntellect for both models, temperature 0). Not exact token replay: the reasoning is placed at the start of the visible reply, not in the hidden thinking channel. Frozen held-out puzzles from `data/items.jsonl`, the first 20 of each length. Run 6 Dec 2026.

**Edit.** The playground's "Swap in a false step" on the last middle step: the true entity becomes the decoy chain's entity, and the text stops right after that sentence. Control: the same cut, unswapped. Both writers answered all 80 puzzles correctly with full reasoning, so no puzzle was skipped.

![Decoy rate by reader and writer](fig_cross_writer.png)

## Result

**Answer right away.** Lengths 5–8, 20 puzzles each. "Matched" is the 35 puzzles where the unswapped cut gives the right answer in all four cells, so every cell is compared on the same puzzles. Intervals are 95% Wilson.

| Reader ← writer | Decoy, all 80 | Decoy, matched 35 | Unswapped cut correct (of 80) |
| --- | --- | --- | --- |
| Qwen ← Qwen | 76/80 (95%, 88–98) | 33/35 (94%, 81–98) | 77 |
| Qwen ← Inkling | 58/80 (72%, 62–81) | 26/35 (74%, 58–86) | 57 |
| Inkling ← Qwen | 69/80 (86%, 77–92) | 30/35 (86%, 71–94) | 75 |
| Inkling ← Inkling | 35/80 (44%, 33–55) | 14/35 (40%, 26–56) | 54 |

**Keep thinking.** Length 6, 20 puzzles. The unswapped cut was correct in all 80 cells.

| Reader ← writer | Decoy |
| --- | --- |
| Qwen ← Qwen | 2/20 (10%, 3–30) |
| Qwen ← Inkling | 3/20 (15%, 5–36) |
| Inkling ← Qwen | 6/20 (30%, 15–52) |
| Inkling ← Inkling | 3/20 (15%, 5–36) |

## What it means

1. **The writer matters more than the reader.** A false step in Qwen's reasoning sends both readers to the decoy most of the time (94%, 86% on matched puzzles). The same edit in Inkling's reasoning moves Qwen less (74%) and Inkling much less (40%).
2. **Inkling is also the harder reader to move.** On the same text, Inkling follows the false step less than Qwen: 86% vs 94% on Qwen's reasoning, 40% vs 74% on Inkling's.
3. **Inkling resists mainly its own false step.** Reading Qwen's reasoning, it follows 86% of the time.
4. **Continuing to reason undoes most of it for every pair** (10–30%). At 20 puzzles per cell the four cells cannot be separated.

## Caveats

- **Inkling's cut carries less reasoning.** Unswapped, Inkling's cut gives the right answer only 54–57 of 80 times, against 75–77 for Qwen's. Inkling often opens by copying the fact list, so the first mention of the last intermediate can come before any derivation (the same artifact noted in `results/injection/extensions/transplant/FINDINGS.md`). The matched-35 column removes puzzles where any unswapped cut fails and keeps the same pattern, but it does not show why Inkling's false step weighs less.
- Two models, one provider each, synthetic lookup puzzles with invented names. "Writer" bundles wording, length and how the chain is laid out; this design does not isolate which of these matters.
- Keep-thinking used one length and 20 puzzles.

## Files and reproduction

- `rows_force.jsonl.gz`, `rows_continue.jsonl.gz`: one line per (reader, writer, length) batch, with per-puzzle answers for the edited and control runs.
- `summary.csv`: the tables above (`subset` = `all` or `matched`).
- `fig_cross_writer.png`: the figure.

```bash
.venv/bin/python playground/cross_writer.py run --mode force --hops 5,6,7,8 --n 20     # needs OPENROUTER_API_KEY
.venv/bin/python playground/cross_writer.py run --mode continue --hops 6 --n 20
.venv/bin/python playground/cross_writer.py analyze
```

To try a single pair by hand, open the playground (`python playground/server.py`), pick the answering model and set "Reasoning written by" to the other model.
