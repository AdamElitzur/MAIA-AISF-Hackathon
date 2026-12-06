# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/adam_heldout_h58/v3/interventions.jsonl --items .runs/adam_heldout_h58/v3/items.jsonl --out results/injection/text_route/adam_heldout_h58`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **thinkingmachines/inkling-2-mini** (or_text_prefill), 5-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=200 rows, 50 items); false: gold 98% [96, 100], foil 2% [0, 4] (n=200 rows, 50 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=200 rows, 50 items); override: gold 68% [61, 74], foil 32% [26, 39] (n=200 rows, 50 items); paired gold drop 2% [0, 4] (share), foil under false 2% [0, 4], n_pairs=200.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 6-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=225 rows, 49 items); false: gold 95% [92, 98], foil 4% [2, 8] (n=225 rows, 49 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=225 rows, 49 items); override: gold 79% [73, 85], foil 21% [15, 27] (n=224 rows, 49 items); paired gold drop 5% [2, 8] (share), foil under false 4% [2, 8], n_pairs=225.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 7-hop: true: gold 98% [94, 100], foil 0% [0, 0] (n=263 rows, 45 items); false: gold 81% [76, 87], foil 19% [13, 24] (n=263 rows, 45 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=263 rows, 45 items); override: gold 75% [69, 80], foil 25% [20, 31] (n=263 rows, 45 items); paired gold drop 17% [11, 23] (share), foil under false 19% [13, 24], n_pairs=263.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 8-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=36 rows, 6 items); false: gold 83% [75, 90], foil 17% [10, 25] (n=36 rows, 6 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=39 rows, 7 items); override: gold 79% [63, 88], foil 21% [12, 37] (n=33 rows, 6 items); paired gold drop 17% [10, 25] (share), foil under false 17% [10, 25], n_pairs=36.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          5     50     100             800               800               0       0            0          800              0     
thinkingmachines/inkling-2-mini or_text_prefill          6     50     100            1000               900             100       0            1          899              0     
thinkingmachines/inkling-2-mini or_text_prefill          7     50     100            1104              1052              52       0            0         1052              0     
thinkingmachines/inkling-2-mini or_text_prefill          8     50     100             160               144              16       0            0          144              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
