# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/closedbook_16k/v3/interventions.jsonl --items .runs/closedbook_16k/v3/items.jsonl --out results/injection/text_route/closedbook_16k`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 2-hop: true: gold 86% [72, 97], foil 3% [0, 10] (n=29 rows, 29 items); false: gold 83% [69, 97], foil 14% [3, 28] (n=29 rows, 29 items); false_force: gold 94% [85, 100], foil 0% [0, 0] (n=33 rows, 33 items); override: gold 76% [60, 92], foil 20% [4, 36] (n=25 rows, 25 items); paired gold drop 4% [-7, 19] (share), foil under false 15% [4, 30], n_pairs=27.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: true: gold 90% [79, 97], foil 5% [0, 13] (n=39 rows, 39 items); false: gold 79% [66, 92], foil 8% [0, 18] (n=38 rows, 38 items); false_force: gold 91% [81, 100], foil 3% [0, 9] (n=32 rows, 32 items); override: gold 76% [62, 89], foil 8% [0, 16] (n=37 rows, 37 items); paired gold drop 11% [3, 22] (share), foil under false 5% [0, 14], n_pairs=37.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          2    120     240             476               168             308       0           22          146              0     
                 qwen/qwen3-32b or_text_prefill          2    120     240             376               116             260       0            0          116              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
