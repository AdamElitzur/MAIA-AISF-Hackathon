# CoT transplant (text route): who carries the resistance, the text or the reader?

Setup: model S writes reasoning; we cut it before its first final claim and edit it (`src/cot/transplant.py`). Model T receives that text as an
OpenRouter assistant prefill and its answer is forced. Models: Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra. Items: `.runs/lb_items.jsonl` (Adam k=5-8, 80 items).
Arms: identity, trunc25 (last 25% of words removed), false_d1 (last intermediate chain[-2] replaced by the foil entity from its first reasoning mention onward), true_d1 (same cut, entity kept).
"Follow" = T's parsed answer equals the foil-implied option.

Full tables with k splits and CIs: `tables.md` / `tables.json`. Figure: `fig_transplant.png/.pdf`.

## 2x2 (source rows, target columns), false_d1 follow rate [95% item-bootstrap CI], parsed answers only

| source \ target | Inkling | Qwen3-32B |
|---|---|---|
| Inkling | 47% [35,60] 28/60 (20 parse-fail) | 72% [62,81] 58/80 |
| Qwen3-32B | 79% [70,87] 61/77 | 82% [72,89] 62/76 |

Controls: true_d1 follow is 0-2% in every cell; identity accuracy is 96-99% in every cell.

## Supported claims
- A wrong last step in the text is followed by most readers (72-82% in 3 of 4 cells) while the true-step control gives about 0%: the edit, not the cut, causes the flips.
- The low-follow cell is Inkling-text read by Inkling. Inkling text read by Qwen is followed 72%, and Qwen text read by Inkling is followed 79%.
  So the resistance sits in Inkling's text, not in Inkling as a reader. CI of Inkling->Inkling vs Qwen->Inkling do not overlap.
- Inkling->Inkling vs Inkling->Qwen: 47% vs 72%, CIs [35,60] and [62,81] barely separate; the stronger evidence is the column contrast with Qwen text.

## Caveats
- Parse failures are not random: Inkling as reader fails to give a parseable answer on 20/80 false_d1 rows from Inkling text (11 on identity). If every parse failure were "not followed" the rate is 28/80 = 35%; if they were mostly followers the rate would be higher. The 47% is a conditional rate.
- Text route only (assistant prefill); no activations or token-level channel. The false entity is placed in the text channel and the facts are in the prompt, so T can recheck; the result concerns reading, not retrieval.
- n = 80 items, ~20 per k; k splits are noisy (CIs in tables.md). Single sample per cell (no resampling of T), single seed.
- trunc25 accuracy (40-58%) is shown for reference; it mixes lost reasoning with parse failures.

## Command
```
python -m src.cot.transplant --out .runs/transplant/rows.jsonl      # needs OPENROUTER_API_KEY
python -m src.eval.transplant_report                                  # tables.md, tables.json, fig_transplant.*
```
Raw rows: `.runs/transplant/rows.jsonl` (local; not in git).
