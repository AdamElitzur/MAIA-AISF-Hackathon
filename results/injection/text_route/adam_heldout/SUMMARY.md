# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/adam_heldout/v3/interventions.jsonl --items .runs/adam_heldout/v3/items.jsonl --out results/injection/text_route/adam_heldout`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=50 rows, 50 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=50 rows, 50 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=48 rows, 48 items); override: gold 88% [78, 96], foil 12% [4, 22] (n=49 rows, 49 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=50.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 3-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=5 rows, 3 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=2 rows, 1 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=6 rows, 3 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=2.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items                                                       note
thinkingmachines/inkling-2-mini or_text_prefill          1     50     100               0                 0               0       0            0            0             50 one-hop: no intermediate entity, outside the anchor cohort
thinkingmachines/inkling-2-mini or_text_prefill          2     50     100             199               199               0       0            2          197              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          3     50     100              19                13               6       0            0           13              0                                                           
thinkingmachines/inkling-2-mini or_text_prefill          4     50     100               0                 0               0       0            0            0              0                                                           

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
