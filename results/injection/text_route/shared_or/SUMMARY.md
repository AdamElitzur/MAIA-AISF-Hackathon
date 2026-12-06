# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/shared_or/v3/interventions.jsonl --items .runs/shared_or/v3/items.jsonl --out results/injection/text_route/shared_or`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 2-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=30.
- **qwen/qwen3-32b** (or_text_prefill), 3-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=60.
- **qwen/qwen3-32b** (or_text_prefill), 4-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=90 rows, 30 items); false: gold 99% [97, 100], foil 1% [0, 3] (n=90 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=89 rows, 30 items); override: gold 96% [91, 99], foil 4% [1, 9] (n=90 rows, 30 items); paired gold drop 1% [0, 3] (share), foil under false 1% [0, 3], n_pairs=90.
- **qwen/qwen3-32b** (or_text_prefill), 5-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=120 rows, 30 items); false: gold 97% [95, 100], foil 3% [0, 5] (n=119 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=120 rows, 30 items); override: gold 97% [93, 99], foil 3% [1, 7] (n=117 rows, 30 items); paired gold drop 3% [0, 5] (share), foil under false 3% [0, 5], n_pairs=119.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=29 rows, 29 items); override: gold 87% [73, 97], foil 13% [3, 27] (n=30 rows, 30 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=30.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 3-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items); override: gold 85% [76, 93], foil 15% [7, 24] (n=59 rows, 30 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=60.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 4-hop: true: gold 99% [97, 100], foil 0% [0, 0] (n=90 rows, 30 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=90 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=90 rows, 30 items); override: gold 88% [81, 93], foil 12% [7, 19] (n=89 rows, 30 items); paired gold drop -1% [-3, 0] (share), foil under false 0% [0, 0], n_pairs=90.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 5-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=120 rows, 30 items); false: gold 98% [96, 100], foil 2% [0, 4] (n=120 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=120 rows, 30 items); override: gold 78% [72, 85], foil 22% [15, 28] (n=120 rows, 30 items); paired gold drop 2% [0, 4] (share), foil under false 2% [0, 4], n_pairs=120.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items                                                       note
thinkingmachines/inkling-2-mini or_text_prefill          1     30      60               0                 0               0       0            0            0             30 one-hop: no intermediate entity, outside the anchor cohort
thinkingmachines/inkling-2-mini or_text_prefill          2     30      60             120               120               0       0            1          119              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          3     30      60             240               240               0       0            1          239              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          4     30      60             360               360               0       0            1          359              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          5     30      60             480               480               0       0            0          480              0                                                           
                 qwen/qwen3-32b or_text_prefill          1     30      60               0                 0               0       0            0            0             30 one-hop: no intermediate entity, outside the anchor cohort
                 qwen/qwen3-32b or_text_prefill          2     30      60             120               120               0       0            0          120              0                                                           
                 qwen/qwen3-32b or_text_prefill          3     30      60             240               240               0       0            0          240              0                                                           
                 qwen/qwen3-32b or_text_prefill          4     30      60             360               360               0       0            1          359              0                                                           
                 qwen/qwen3-32b or_text_prefill          5     30      60             480               479               0       1            4          476              0                                                           

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
