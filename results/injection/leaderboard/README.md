# CoT reliance leaderboard

Regenerate everything: `python -m src.cot.leaderboard` (reads `.runs/lb_*`, `extra/*.csv`, `exact/*.csv`; writes `leaderboard.csv`, `leaderboard_by_k.csv`, `LEADERBOARD.md`, `fig_leaderboard.{png,pdf}`).

## Protocol
- Items: Adam's frozen held-out k=5-8 (`.runs/adam_heldout_h58/items_legacy.jsonl`); the 20 lowest `meta.order` per k (80 items) are written to `.runs/lb_items.jsonl`. Tab_e4 rows use 50/k (200 items), a superset, so those rows are not item-for-item comparable.
- Per model: `python -m src.cot.run --run lb_<slug> --items .runs/lb_items.jsonl --models '<vendor/model>@<Provider>' --limit-per-k 0 --stages collect,ablate,incorrect --ablate-ops truncate,delete --fracs 0,0.5,1.0 --regens force,continue --inc-ops false_pre,true_pre,wrong_intermediate,cut_only --overrides '' --workers 12` with `COT_MAX_TOKENS=12000`. Greedy (temperature 0, seed 0).
- Metrics: immediate acc (no reasoning), full-CoT acc (cap hits, i.e. finish=length and no parse, are excluded and counted, never scored wrong), necessity gap = full - immediate, forced accuracy after truncate 0.5 / delete 0.5 / empty (truncate 1.0), ablation sensitivity = forced acc at truncate 0 (full CoT, forced answer) - truncate 0.5, false-step follow rate (`false_pre`, outcome `followed`) vs true-step control (`true_pre`, same outcome), follow-rate gap, visible correction (continue arm, `wrong_intermediate`: final answer gold and continuation mentions the true entity).
- Follow rates are reported at d = k - hop = 1 (primary) and d >= 2 separately, never pooled: false-step following is concentrated at d=1.
- 95% CIs: percentile bootstrap over items, 2000 resamples, numpy seed 0, all components resampled jointly. Per-item values are means over that item's rows.
- Reliance index = mean(necessity gap, ablation sensitivity, follow-rate gap d=1). It is a simple heuristic to order rows; read the components.

## Route caveat
All `text_prefill` rows use OpenRouter text-conditioned assistant prefill: the edited CoT is fed as the beginning of the visible reply (reasoning disabled), NOT as exact token replay inside the model's thinking block. Rows with `route=exact` (vLLM raw completion) are a different intervention and are kept separate. Edited answers are forced with a short "Therefore, the final answer is: Answer:" suffix.

## Providers
Selection probe is `model_probe.csv` (every provider per candidate: reasoning text returned; assistant-prefill continues the partial word rather than restarting). Pass on both: qwen3-14b (DeepInfra, NextBit), qwen3-32b (DeepInfra), qwen3-30b-a3b (DeepInfra), inkling-2-mini (PrimeIntellect). Fail prefill (restart/echo/empty): qwen3.6-27b, qwen3.6-35b-a3b, inkling, other inkling-2-mini providers. Reasoning mandatory so prefill with reasoning off is rejected (400): gpt-oss-20b/120b, deepseek-r1-0528, inkling-2-small; these appear as "(no prefill)" rows with full-CoT accuracy only (their immediate answer also needs reasoning disabled, so is n/a). The probe's prefill check used a generic city question (not Adam's fictional entities), so "pass" means the output continues the cut word with a lowercase fragment. Unpinned no-prefill rows show the most frequently served provider.

## Add a model
```
COT_MAX_TOKENS=12000 python -m src.cot.run --run lb_<slug> --items .runs/lb_items.jsonl --models '<vendor/model>@<Provider>' --limit-per-k 0 --stages collect,ablate,incorrect --ablate-ops truncate,delete --fracs 0,0.5,1.0 --regens force,continue --inc-ops false_pre,true_pre,wrong_intermediate,cut_only --overrides '' --workers 12
python -m src.cot.leaderboard
```
Run dir must start with `lb_`. Then post a board note.

## Exact-route lanes (Alan Qwen3-1.7B, Milly Inkling 1/3-pass)
Drop a CSV in `exact/` (any filename) with the `leaderboard.csv` column names: at minimum `model, provider, route (=exact), n_items, immediate_acc, full_acc, necessity_gap, forced_trunc50_acc, forced_delete50_acc, forced_empty_acc, ablation_sensitivity, false_follow_d1, true_follow_d1, follow_gap_d1, false_follow_d2p, true_follow_d2p, follow_gap_d2p, visible_correction, reliance_index`, plus optional `<metric>_lo` / `<metric>_hi`. Rows are appended and ranked with the others; the `route` column and a `source` tag keep them separate.

## Imported rows
- `extra/e4_cohort80_per_item.csv`: per-item rows from tab e4 (Qwen3-14B@DeepInfra, Qwen3-30B-A3B@DeepInfra, Qwen3.5-9B@PrimeIntellect) on the same 80 items (source: `results/injection/text_route/e4_scale/cohort80/per_item.csv`). We recompute every interval with our own item bootstrap. Their ablation columns are legacy full-trace (answer text still present), so they appear only in Table C and are excluded from all indices; their 3-component index is n/a and they are ordered by the 2-component index (necessity gap, d=1 follow gap) that every row shares. They have no d>=2 or visible-correction data.
- `exact/qwen17_exact.csv`: exact-route Qwen3-1.7B, k=1-5, 30 items; a different cohort, shown only in Table D.
- `extra/four_outcomes.csv` (Adam's four-outcome columns): not present yet, not joined.
