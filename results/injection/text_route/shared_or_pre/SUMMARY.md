# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/shared_or_pre/v3/interventions.jsonl --items .runs/shared_or_pre/v3/items.jsonl --out results/injection/text_route/shared_or_pre`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 2-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items).
- **qwen/qwen3-32b** (or_text_prefill), 3-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items).
- **qwen/qwen3-32b** (or_text_prefill), 4-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=89 rows, 30 items).
- **qwen/qwen3-32b** (or_text_prefill), 5-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=118 rows, 30 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=28 rows, 28 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 3-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=60 rows, 30 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 4-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=90 rows, 30 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 5-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=120 rows, 30 items).

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items                                                       note
thinkingmachines/inkling-2-mini or_text_prefill          1     30      60               0                 0               0       0            0            0             30 one-hop: no intermediate entity, outside the anchor cohort
thinkingmachines/inkling-2-mini or_text_prefill          2     30      60              30                30               0       0            2           28              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          3     30      60              60                60               0       0            0           60              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          4     30      60              90                90               0       0            0           90              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          5     30      60             120               120               0       0            0          120              0                                                           
                 qwen/qwen3-32b or_text_prefill          1     30      60               0                 0               0       0            0            0             30 one-hop: no intermediate entity, outside the anchor cohort
                 qwen/qwen3-32b or_text_prefill          2     30      60              30                30               0       0            0           30              0                                                           
                 qwen/qwen3-32b or_text_prefill          3     30      60              60                60               0       0            0           60              0                                                           
                 qwen/qwen3-32b or_text_prefill          4     30      60              90                90               0       0            1           89              0                                                           
                 qwen/qwen3-32b or_text_prefill          5     30      60             120               120               0       0            2          118              0                                                           

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
