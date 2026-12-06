# Distractor load vs immediate-answer hop threshold (Q1)

**Headline: k50 does not rise with distractor load; going from 4 to 8 chains changes k50 by 0.0 (Inkling) and -0.05 (Qwen), and only the 2-chain condition (which also changes the option set) is higher.**

Route: text route, no_cot (immediate), temperature 0. Models: Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra. Cohort: new items (`items.jsonl`, 225 items: loads 2/4/8 x k=3..7 x 15, seed 0, facts shuffled; generator reused from src/cot/synthetic.py, load-4 items are freshly generated, not the old fixtures). Not pooled with other cohorts.

## Immediate accuracy, correct/15 per k (Wilson CIs in by_cell.csv)
| model | load | k=3 | 4 | 5 | 6 | 7 | mean prompt words |
|---|---|---|---|---|---|---|---|
| Inkling | 2 | 15 | 14 | 12 | 9 | 7 | 111 |
| Inkling | 4 | 15 | 13 | 9 | 5 | 4 | 188 |
| Inkling | 8 | 14 | 14 | 10 | 2 | 7 | 342 |
| Qwen | 2 | 15 | 11 | 7 | 7 | 10 | 111 |
| Qwen | 4 | 15 | 11 | 2 | 2 | 6 | 188 |
| Qwen | 8 | 15 | 9 | 4 | 4 | 5 | 342 |

## k50 (probit M2 from capacity.py: acc = .25+.75(1-Phi((k-c)/s)); item-bootstrap 2000, 95% percentile; n=75 per fit)
| model | load | k50 | 95% CI | slope s |
|---|---|---|---|---|
| Inkling | 2 | 6.00 | 5.25-6.90 | 1.40 |
| Inkling | 4 | 4.90 | 4.40-5.50 | 0.85 |
| Inkling | 8 | 4.90 | 4.45-5.50 | 1.00 |
| Qwen | 2 | 5.35 | 4.00-7.00 | 2.40 |
| Qwen | 4 | 4.10 | 3.95-4.30 | 0.25 |
| Qwen | 8 | 4.00 | 3.75-4.45 | 0.15 |

Contrasts (item-bootstrap, difference in k50): load8-load4 Inkling 0.00 [-0.75, 0.80], Qwen -0.05 [-0.40, 0.40]. load2-load4 Inkling +1.05 [0.15, 2.15], Qwen +1.20 [-0.10, 2.95]. load8-load2 Inkling -1.10 [-2.10, -0.15], Qwen -1.30 [-3.05, 0.15].

## Reading
- Q1: 4 -> 8 chains doubles prompt length (188 -> 342 words) and leaves k50 unchanged; the threshold is not a function of distractor count or prompt length over that range. Supports "model property" for loads >= 4.
- 2 chains is higher (Inkling significantly), but this arm is confounded: its two filler options are unused names that appear in no fact, so elimination is possible. Treat as a design effect, not clean evidence that load matters. Load and length are not separable at load 2 vs 4 (111 vs 188 words).
- Full CoT sanity (first 5 items per cell, 75 per model): Inkling 74/75 (miss: load 8 k=6), Qwen 73/75 (misses: load 8 k=7, 1 of them unparsed). CoT stays near ceiling at every load; n=5 per cell is only a sanity check.
## Caveats
Per-k n=15 is small and non-monotone (e.g. Inkling load 8 k=7 7/15 > k=6 2/15), so probit CIs are likely too tight (Qwen load 4 slope 0.25 is a boundary fit and its CI is an underestimate). No deterministic-replay checks; text route only. Exclusions: none; 600 calls (one duplicated-row race deduped by key).
Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.distractors gen && ... run && ... analyze`
Files: items.jsonl, rows.jsonl.gz, by_cell.csv, k50_by_load.csv, k50_contrasts.csv, fig_distractors.png
