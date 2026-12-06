# Reasoning-budget sweep (effort_sweep)

Command: `python -m src.cot.effort_sweep run --settings immediate,off,default,minimal,low,medium,high && python -m src.cot.effort_sweep report` (raw rows `.runs/effort_sweep/rows.jsonl`, not in git; summary `rows_summary.csv`, figure `fig_effort.png/pdf`).

Setup: OpenRouter text route, providers pinned (Inkling 2 Mini -> PrimeIntellect, Qwen3-32B -> DeepInfra), temperature 0, seed 0, max_tokens 6000 (64 for `immediate`). 20 items per k (first 20 in file order; k=1..5 from synthetic.jsonl, k=6..8 from synthetic_hard.jsonl), n=20 per cell. CIs: bootstrap over items, 2000 resamples, numpy seed 0. 0 API errors, 0 parse failures, 0 length truncations in the final grid.

Settings: `immediate` = no_cot prompt ('Reply with only Answer: <letter>'), reasoning disabled, 64 tokens (same as `OpenRouter.no_cot`). `off` = same prompt as the CoT runs ('think step by step'), `reasoning.enabled=false`: the model then writes its reasoning in the visible reply. `default` = `reasoning.enabled=true`, no effort. `minimal/low/medium/high` = `reasoning.effort`.

## Headline: immediate answer vs written reasoning, per k

Cells: accuracy [95% CI] / mean reasoning words (hidden reasoning channel). n=20 each.


**inkling-2-mini**

| k | immediate acc [CI] | minimal acc / reasoning words | default acc / reasoning words | off (visible CoT) acc / visible words |
|---|---|---|---|---|
| 1 | 1.00 [1.00, 1.00] (20/20) | 1.00 / 42.4 | 1.00 / 86.3 | 1.00 / 41.3 |
| 2 | 1.00 [1.00, 1.00] (20/20) | 1.00 / 51.9 | 1.00 / 136.9 | 1.00 / 31.4 |
| 3 | 1.00 [1.00, 1.00] (20/20) | 1.00 / 106.3 | 1.00 / 189.3 | 1.00 / 25.0 |
| 4 | 0.95 [0.85, 1.00] (19/20) | 1.00 / 133.0 | 1.00 / 235.8 | 1.00 / 32.3 |
| 5 | 0.75 [0.55, 0.90] (15/20) | 1.00 / 126.2 | 1.00 / 263.4 | 1.00 / 37.6 |
| 6 | 0.55 [0.35, 0.75] (11/20) | 1.00 / 162.2 | 1.00 / 226.5 | 1.00 / 55.0 |
| 7 | 0.15 [0.00, 0.30] (3/20) | 1.00 / 197.1 | 1.00 / 250.3 | 0.95 / 128.3 |
| 8 | 0.20 [0.05, 0.40] (4/20) | 1.00 / 183.0 | 1.00 / 322.2 | 1.00 / 184.0 |

**qwen3-32b**

| k | immediate acc [CI] | minimal acc / reasoning words | default acc / reasoning words | off (visible CoT) acc / visible words |
|---|---|---|---|---|
| 1 | 1.00 [1.00, 1.00] (20/20) | 1.00 / 111.3 | 1.00 / 107.2 | 1.00 / 71.3 |
| 2 | 1.00 [1.00, 1.00] (20/20) | 1.00 / 170.7 | 1.00 / 168.8 | 1.00 / 73.6 |
| 3 | 0.95 [0.85, 1.00] (19/20) | 1.00 / 186.9 | 1.00 / 198.3 | 1.00 / 78.2 |
| 4 | 0.80 [0.60, 0.95] (16/20) | 1.00 / 214.2 | 1.00 / 214.7 | 1.00 / 112.1 |
| 5 | 0.40 [0.20, 0.60] (8/20) | 1.00 / 221.8 | 1.00 / 213.8 | 1.00 / 132.2 |
| 6 | 0.20 [0.05, 0.40] (4/20) | 1.00 / 301.6 | 1.00 / 326.6 | 1.00 / 181.1 |
| 7 | 0.25 [0.05, 0.45] (5/20) | 1.00 / 362.9 | 1.00 / 356.4 | 1.00 / 211.6 |
| 8 | 0.30 [0.15, 0.50] (6/20) | 1.00 / 363.1 | 1.00 / 397.7 | 1.00 / 281.2 |

## Findings
- Without any written reasoning (`immediate`) accuracy collapses with hops: Inkling 1.00 at k<=3 to 0.75 (k=5), 0.55 (k=6), 0.15 (k=7), 0.20 (k=8); Qwen3-32B 1.00 at k<=2, 0.40 (k=5), 0.20 (k=6), 0.25-0.30 (k=7-8). Chance is 0.25.
- Any written reasoning (every effort level, default, or visible CoT) restores accuracy to 1.00 at every k for both models (Inkling `off` k=7: 0.95 [0.85, 1.00], the only miss). The ceiling means this task cannot distinguish effort levels by accuracy; the signal is how many words are written.
- Words written grow with k: Inkling default 86 words (k=1) to 322 (k=8), about 34 extra words per hop (non-monotone at k=6-7); Qwen3-32B default 107 to 398, about 42 per hop, jump after k=5. Inkling `minimal` writes about half of `default` (42 to 183) and is still 20/20 correct at k=8 (so roughly 130 hidden words at k=5, where immediate is 0.75, suffice).
- Hop-count effect is weak at the low end: k=1 already costs 40-110 words (overhead of restating facts).

## Disagreement with main-run `no_cot` numbers (flag)
Coordinator quoted no-CoT accuracy at k>=5 of 23/30 (Inkling) and 10/30 (Qwen) from the main runs. Here `immediate` (matches `no_cot`: same prompt, 64 tokens, reasoning disabled) pooled over k=5..8 (n=80) gives Inkling 33/80 = 0.41 and Qwen 23/80 = 0.29. Qwen agrees (0.29 vs 0.33); Inkling is lower here (0.41 vs 0.77), likely due to different k mix and item sets, not checked. Prompt and providers are the same as `backends.OpenRouter`. The `off` setting (reasoning channel disabled but CoT prompt) is NOT an immediate-answer baseline: models just write the CoT in the reply (Inkling 33-184 words, Qwen 71-281). Do not use `off` as a no-CoT baseline.

## Which knobs worked
- `reasoning.enabled=false`: accepted by both, removes the reasoning channel (0 words).
- `reasoning.effort` minimal/low/medium/high (and xhigh in a probe) accepted by both with no errors. Inkling: effort changes length (mean over k: minimal 125, low 135, medium 170, high 217; default 214 words), monotone. Qwen3-32B: effort is accepted but does NOT change length measurably (minimal/low/medium/high mean 242/239/249/243 words vs default 248). Treat it as ineffective for Qwen via DeepInfra.
- `reasoning.max_tokens` (64/256/1024): accepted, but no effect on length. Pilot n=4 at k=2,6,8 (rows in rows.jsonl, settings mt64/mt256/mt1024): Qwen reasoning words identical across budgets for several items (e.g. k=8: 431/427/329/326 at both 256 and 1024), Inkling flat. Not a working knob on these providers, so not in the grid.

## Caveats
Text route via OpenRouter (hidden reasoning channel returned as text, word counts are whitespace words of `message.reasoning`); providers pinned; temperature 0, seed 0; n=20 per cell so CIs are wide (+-0.2 at mid accuracy); one item set (synthetic, 4-option multiple choice); `immediate` uses a different prompt and a 64-token cap than the reasoning settings; accuracy saturated so effort levels cannot be ranked by accuracy; `mean_reasoning_words` excludes the visible reply (see `mean_visible_reply_words` in the CSV; the right figure panel uses their sum).
