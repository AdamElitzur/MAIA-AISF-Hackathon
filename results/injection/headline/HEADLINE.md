# Headline figures (injection lane)

Reproduce: `python -m src.eval.headline` (numpy seed 0, 2000 item bootstrap resamples; the exact-route rows are read from `origin/main:results/replay/qwen17-heldout-preanswer/scores.jsonl` if the file is not in the working tree). Every plotted number is in `headline.csv`. Rows excluded from rates are in `excluded_rows.json`.

## Figure 1
![fig1](fig1_last_step.png)

**Claim:** When a false intermediate replaces the last written step (d=1), a forced answer follows it far more often than for earlier steps (d>=2) or a true-step control: Qwen3-32B 81.7% (n=350 items) vs 0.9% (276) and 0.4% (355); Inkling 2 Mini 25.4% (331) vs 0.5% (266) and 0.4% (328); Qwen3-1.7B (exact) 12/22 = 54.5% vs 1/36 (18 items) and 0/22.

## Figure 2
![fig2](fig2_ablation.png)

**Claim:** Cutting the end of the written CoT removes the benefit quickly, while deleting random words barely hurts until most of the text is gone: at 50% ablated, Qwen3-32B accuracy is 0.28 (cut) vs 0.94 (random delete) and Inkling 0.51 vs 0.95; no-CoT floors are 0.33 (Qwen3-32B) and 0.44 (Inkling), both n=80 items. Cut-from-end reaches the floor by 50% (Qwen3-32B) or 100% (Inkling).

## Cohorts and routes
- Fig 1 text route: `.runs/adam_heldout_pre`, `.runs/hard_pre`, `.runs/shared_or_pre`, pooled; per-set rows are in the CSV (`cohort`). Units for CIs are (set, item); d = k - hop; true-step control pools all d. Rates are over rows with outcome correct/followed/other; parse_fail/not_found/error rows are excluded.
- Fig 1 exact route: Qwen3-1.7B token replay, 22 held-out items (last step, steps_remaining=1) and 36 pairs over 18 items (earlier). Foil rate = readout answer equals the intended foil. CIs are **Wilson** over pairs (not bootstrap), since counts are tiny.
- Fig 2: `.runs/abl_pre_qwen3_32b` (79 items) and `.runs/abl_pre_inkling2mini` (80 items), ops `pre_truncate` (solid) and `pre_delete` (dashed); rows with null pred excluded (so n per point is 71-80 items, see CSV); floor from `no_cot` rows of `.runs/lb_*/traces.jsonl` (all 80 items).

## Caveats
- Text route = text-conditioned OpenRouter prefill with a forced answer, not exact token replay. Exact route = Qwen3-1.7B only.
- All puzzle facts remain in the prompt; this measures reliance on the written step, not memory of facts.
- Inkling parse failures are frequent in forced arms: excluded 29/360 (d=1), 120/780 (d>=2), 126/1140 (true) rows; Qwen3-32B 10/360, 31/780, 39/1140. If parse failures correlate with the outcome, Inkling rates are biased.
- Fig 2: Inkling drops 57/1280 rows and Qwen3-32B 8/1264 as null pred; Inkling's non-null rate at 0% cut is lower (71 items), so curve points cover different item subsets.
- The early-step exact comparison (18 items, all also in the last-step bin) is exploratory. Bootstrap CIs resample items, treating the 3 sets as independent; Qwen d>=2 and Inkling lower limits near 0 are percentile bounds.
- No multiple-comparison correction; no seeds varied beyond the stored runs.


**Answer-leak check (tab e4, `results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md`, `python3 -m src.eval.headline_leakcheck`):** dropping d=1 rows whose cut prefix already names the gold/foil final entity more than any other option, the false-last-step foil rate is Qwen3-32B 284/329 = 86% (Wilson 82-90) and Inkling 84/295 = 28% (24-34); leaked rows follow 2/21 and 0/36. The claim gets slightly stronger.
