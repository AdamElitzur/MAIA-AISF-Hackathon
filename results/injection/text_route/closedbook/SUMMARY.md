# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/closedbook/v3/interventions.jsonl --items .runs/closedbook/v3/items.jsonl --out results/injection/text_route/closedbook`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 2-hop: true: gold 82% [71, 93], foil 7% [0, 16] (n=45 rows, 45 items); false: gold 77% [63, 88], foil 21% [9, 33] (n=43 rows, 43 items); false_force: gold 83% [72, 93], foil 11% [2, 20] (n=46 rows, 46 items); override: gold 73% [60, 84], foil 20% [9, 33] (n=45 rows, 45 items); paired gold drop 7% [-2, 17] (share), foil under false 21% [10, 33], n_pairs=42.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: true: gold 93% [83, 100], foil 0% [0, 0] (n=41 rows, 41 items); false: gold 90% [80, 98], foil 2% [0, 8] (n=40 rows, 40 items); false_force: gold 90% [77, 100], foil 3% [0, 10] (n=30 rows, 30 items); override: gold 89% [78, 97], foil 0% [0, 0] (n=37 rows, 37 items); paired gold drop 5% [0, 12] (share), foil under false 2% [0, 8], n_pairs=40.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          2    120     240             480               168             312       0           20          148              0     
                 qwen/qwen3-32b or_text_prefill          2    120     240             480               187             292       1            9          179              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
