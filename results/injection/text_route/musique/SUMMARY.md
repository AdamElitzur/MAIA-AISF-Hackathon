# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/musique/v3/interventions.jsonl --items .runs/musique/v3/items.jsonl --out results/injection/text_route/musique`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=28 rows, 28 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=28 rows, 28 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=26 rows, 26 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=26 rows, 26 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=28.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 3-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=20 rows, 10 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=20 rows, 10 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=23 rows, 12 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=18 rows, 10 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=20.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          2     30      60             111               111               0       0            3          108              0     
thinkingmachines/inkling-2-mini or_text_prefill          3     30      60             123                81              42       0            0           81              0     
thinkingmachines/inkling-2-mini or_text_prefill          4     30      60               0                 0               0       0            0            0              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
