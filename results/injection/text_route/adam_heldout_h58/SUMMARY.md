# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/adam_heldout_h58/v3/interventions.jsonl --items .runs/adam_heldout_h58/v3/items.jsonl --out results/injection/text_route/adam_heldout_h58`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 5-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=110 rows, 28 items); false: gold 96% [93, 99], foil 4% [1, 7] (n=109 rows, 28 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=112 rows, 29 items); override: gold 92% [85, 98], foil 8% [2, 15] (n=104 rows, 26 items); paired gold drop 4% [1, 7] (share), foil under false 4% [1, 7], n_pairs=109.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 5-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=200 rows, 50 items); false: gold 98% [96, 100], foil 2% [0, 4] (n=200 rows, 50 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=200 rows, 50 items); override: gold 68% [61, 74], foil 32% [26, 39] (n=200 rows, 50 items); paired gold drop 2% [0, 4] (share), foil under false 2% [0, 4], n_pairs=200.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 6-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=225 rows, 49 items); false: gold 95% [92, 98], foil 4% [2, 8] (n=225 rows, 49 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=225 rows, 49 items); override: gold 79% [73, 85], foil 21% [15, 27] (n=224 rows, 49 items); paired gold drop 5% [2, 8] (share), foil under false 4% [2, 8], n_pairs=225.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 7-hop: true: gold 98% [95, 100], foil 0% [0, 0] (n=286 rows, 49 items); false: gold 81% [76, 86], foil 19% [14, 24] (n=286 rows, 49 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=286 rows, 49 items); override: gold 74% [69, 80], foil 26% [20, 31] (n=285 rows, 49 items); paired gold drop 17% [11, 23] (share), foil under false 19% [14, 24], n_pairs=286.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 8-hop: true: gold 100% [99, 100], foil 0% [0, 1] (n=325 rows, 50 items); false: gold 90% [86, 93], foil 10% [7, 14] (n=325 rows, 50 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=325 rows, 50 items); override: gold 83% [79, 87], foil 17% [13, 21] (n=325 rows, 50 items); paired gold drop 10% [7, 13] (share), foil under false 10% [7, 14], n_pairs=325.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          5     50     100             800               800               0       0            0          800              0     
thinkingmachines/inkling-2-mini or_text_prefill          6     50     100            1000               900             100       0            1          899              0     
thinkingmachines/inkling-2-mini or_text_prefill          7     50     100            1200              1144              56       0            1         1143              0     
thinkingmachines/inkling-2-mini or_text_prefill          8     50     100            1400              1300             100       0            0         1300              0     
                 qwen/qwen3-32b or_text_prefill          5     50     100             436               436               0       0            1          435              0     
                 qwen/qwen3-32b or_text_prefill          6     50     100               0                 0               0       0            0            0              0     
                 qwen/qwen3-32b or_text_prefill          7     50     100               0                 0               0       0            0            0              0     
                 qwen/qwen3-32b or_text_prefill          8     50     100               0                 0               0       0            0            0              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
