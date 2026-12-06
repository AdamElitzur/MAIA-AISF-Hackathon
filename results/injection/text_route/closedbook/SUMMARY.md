# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/closedbook/v3/interventions.jsonl --items .runs/closedbook/v3/items.jsonl --out results/injection/text_route/closedbook`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: true: gold 89% [74, 100], foil 0% [0, 0] (n=19 rows, 19 items); false: gold 94% [82, 100], foil 0% [0, 0] (n=17 rows, 17 items); false_force: gold 85% [62, 100], foil 8% [0, 23] (n=13 rows, 13 items); override: gold 92% [77, 100], foil 0% [0, 0] (n=13 rows, 13 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=17.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          2    120     240             211                71             140       0            9           62              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
