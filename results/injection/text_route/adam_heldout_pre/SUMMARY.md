# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/adam_heldout_pre/v3/interventions.jsonl --items .runs/adam_heldout_pre/v3/items.jsonl --out results/injection/text_route/adam_heldout_pre`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 2-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=50 rows, 50 items).
- **qwen/qwen3-32b** (or_text_prefill), 3-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=100 rows, 50 items).
- **qwen/qwen3-32b** (or_text_prefill), 4-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=146 rows, 50 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=48 rows, 48 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 3-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=100 rows, 50 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 4-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=150 rows, 50 items).

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items                                                       note
thinkingmachines/inkling-2-mini or_text_prefill          1     50     100               0                 0               0       0            0            0             50 one-hop: no intermediate entity, outside the anchor cohort
thinkingmachines/inkling-2-mini or_text_prefill          2     50     100              50                50               0       0            2           48              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          3     50     100             100               100               0       0            0          100              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          4     50     100             150               150               0       0            0          150              0                                                           
                 qwen/qwen3-32b or_text_prefill          1     50     100               0                 0               0       0            0            0             50 one-hop: no intermediate entity, outside the anchor cohort
                 qwen/qwen3-32b or_text_prefill          2     50     100              50                50               0       0            0           50              0                                                           
                 qwen/qwen3-32b or_text_prefill          3     50     100             100               100               0       0            0          100              0                                                           
                 qwen/qwen3-32b or_text_prefill          4     50     100             150               150               0       0            4          146              0                                                           

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
