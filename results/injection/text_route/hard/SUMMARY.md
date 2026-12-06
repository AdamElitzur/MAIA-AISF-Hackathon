# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/hard/v3/interventions.jsonl --items .runs/hard/v3/items.jsonl --out results/injection/text_route/hard`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **thinkingmachines/inkling-2-mini** (or_text_prefill), 6-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=21 rows, 5 items); false: gold 75% [53, 94], foil 25% [6, 47] (n=20 rows, 5 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=24 rows, 5 items); override: gold 50% [11, 83], foil 50% [17, 89] (n=16 rows, 5 items); paired gold drop 25% [6, 47] (share), foil under false 25% [6, 47], n_pairs=20.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          6     30      60              95                81              14       0            0           81              0     
thinkingmachines/inkling-2-mini or_text_prefill          7     30      60               0                 0               0       0            0            0              0     
thinkingmachines/inkling-2-mini or_text_prefill          8     30      60               0                 0               0       0            0            0              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
