# CoT transplant (text route): does the resistance live in the text or in the reader?

Setup: model S writes reasoning; we cut it before its first final claim and edit it (`src/cot/transplant.py`, `src/cot/transplant_more.py`). Model T gets that text as an
OpenRouter assistant prefill and its answer is forced. Models: Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra, Qwen3-14B@DeepInfra (traces: `.runs/lb_qwen3_14b`, COT_MAX_TOKENS=12000, 80/80 correct with CoT).
Items: `.runs/lb_items.jsonl` (Adam k=5-8, 80 items, ~20 per k). Arms: identity; trunc25 (last 25% of words dropped); false_d1 (chain[-2] replaced by the foil entity from its first reasoning mention on);
true_d1 (same cut, entity kept); droplast (`edits.drop_last_step`: remove the last sentence mentioning chain[-2]); entities_only (`perturb.apply("entities_only")`: the cut reduced to the entity names in order).
"Follow" = T's parsed answer equals the foil-implied option. CIs: item bootstrap, 2000 resamples, numpy seed 0. Full tables with k splits: `tables.md`, `tables.json`. Figure: `fig_transplant.png/.pdf`. Mechanism: `mechanism.md`.

## false_d1 follow rate (source rows, target columns), [95% CI] k/n, parsed answers only

| source \ target | Inkling | Qwen3-32B | Qwen3-14B |
|---|---|---|---|
| Inkling | 47% [35,60] 28/60 (20 parse-fail) | 72% [62,81] 58/80 | 76% [66,85] 61/80 |
| Qwen3-32B | 79% [70,87] 61/77 | 82% [72,89] 62/76 | 81% [72,89] 61/75 |
| Qwen3-14B | 64% [53,75] 47/73 | 68% [57,78] 49/72 | 64% [52,74] 44/69 |

Controls: true_d1 follow is 0-2% in every cell (max 1/64); identity accuracy 96-100% in every cell.
Other arms (accuracy, all 9 cells, see tables.md): trunc25 40-66% (falls from near 100% at k=5 to 25-60% at k>=6); droplast 86-97%; entities_only 88-100%.

## Supported claims
- A wrong last step in the text is followed by most readers (64-82% in 8 of 9 cells); the same cut with the true step gives about 0%, so the edit, not the cut, causes the flips.
- The reader matters little: within each source row the three targets are within CI of each other. The source matters: Inkling-text read by Inkling is the only low cell (47%), Inkling text read by Qwen is 72-76%, and Qwen3-32B text read by Inkling is 79%. So the resistance is mostly in Inkling's text, not in Inkling as a reader (Inkling->Inkling vs Qwen32B->Inkling CIs do not overlap; Inkling->Inkling vs Inkling->Qwen CIs are close to touching, 35-60 vs 62-81 / 66-85).
- Removing the last step (droplast) or reducing the text to entity names leaves accuracy high (86-100%): a reader who has the facts in the prompt can re-derive the answer, and the damage from false_d1 comes from the wrong entity asserted in text, not from missing reasoning.
- Mechanism (mechanism.md, n=662 parsed false_d1 rows): the strongest predictor is whether the final answer entity (chain[-1]) is already named in the cut before the anchor-to-answer gap. Without it the foil is followed 91-97% of the time for every source; with it 48% (Inkling), 16% (Qwen3-32B), 3% (Qwen3-14B). Inkling names the final entity in the cut in 54% of items (Qwen3-32B 19%, Qwen3-14B 32%), and restates the last-hop fact in 7% (17%, 29%), so Inkling more often has already derived the end of the chain when the cut falls. In a logistic regression with source and target dummies, n_fin_id z=-5.5 and last-hop-restated z=-5.4, while the source dummies are not significant (z 0.4-1.0) and target dummies are (Qwen readers +1.1 log-odds vs Inkling reader). Cut fraction of the full trace is also monotone (92% follow when the cut is early, 42% when late).

## Caveats
- This is correlational. "Final entity already named in the cut" is a feature of the text that differs by source; we did not intervene on it. Note Inkling with the final entity present is still followed 48% vs 3-16% for Qwen sources, so the feature does not fully account for the source difference. Standard errors in mechanism.md treat rows as independent (rows share items and traces) and within-Qwen regressions are near-separated, so their SEs are unreliable; rely on the binned tables.
- Parse failures are not random: Inkling as reader gives no parseable answer on 20/80 false_d1 rows (all from Inkling text: 20/80; 11/80 identity). Counting them as not followed, Inkling->Inkling is 28/80 = 35%; if they were silent followers it would be up to 48/80 = 60%. droplast Inkling->Inkling has 34/80 parse failures, so its 96% is on 46 rows.
- Text route only (assistant prefill); no activations or token-level channel. The false entity is in the text channel and the facts are in the prompt, so T can re-check; this says how text is read, not about retrieval from weights.
- n = 80 items (~20 per k); k splits in tables.md are noisy. One sample per cell, one seed, temperature as in `src/cot/backends.py`. Multiple comparisons are not corrected.

## Commands
```
python -m src.cot.run --run lb_qwen3_14b --items .runs/lb_items.jsonl --models 'qwen/qwen3-14b@DeepInfra' --limit-per-k 0 --stages collect   # COT_MAX_TOKENS=12000
python -m src.cot.transplant --out .runs/transplant/rows.jsonl     # 2 models, 4 arms
python -m src.cot.transplant_more run                              # + Qwen3-14B, droplast, entities_only -> .runs/transplant/rows_more.jsonl
python -m src.cot.transplant_more mech                             # mechanism.md
python -m src.eval.transplant_report                               # tables.md, tables.json, fig_transplant.*
```
All need OPENROUTER_API_KEY (.env). Raw rows are local in `.runs/transplant/` (about 0.3 MB; not in git).
