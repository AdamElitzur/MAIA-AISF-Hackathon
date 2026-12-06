# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/musique/v3/interventions.jsonl --items .runs/musique/v3/items.jsonl --out results/injection/text_route/musique`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 2-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=28 rows, 28 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=28 rows, 28 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=29 rows, 29 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=28 rows, 28 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=28.
- **qwen/qwen3-32b** (or_text_prefill), 3-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=55 rows, 29 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=56 rows, 29 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=56 rows, 29 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=54 rows, 29 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=55.
- **qwen/qwen3-32b** (or_text_prefill), 4-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=19 rows, 7 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=19 rows, 7 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=20 rows, 8 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=15 rows, 5 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=19.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 2-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=29 rows, 29 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=27 rows, 27 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=30 rows, 30 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=29.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 3-hop: true: gold 98% [94, 100], foil 0% [0, 0] (n=53 rows, 28 items); false: gold 98% [94, 100], foil 0% [0, 0] (n=52 rows, 28 items); false_force: gold 96% [89, 100], foil 0% [0, 0] (n=55 rows, 28 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=51 rows, 27 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=51.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 4-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=80 rows, 30 items); false: gold 100% [100, 100], foil 0% [0, 0] (n=79 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=86 rows, 30 items); override: gold 100% [100, 100], foil 0% [0, 0] (n=71 rows, 28 items); paired gold drop 0% [0, 0] (share), foil under false 0% [0, 0], n_pairs=75.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          2     30      60             120               120               0       0            4          116              0     
thinkingmachines/inkling-2-mini or_text_prefill          3     30      60             240               219              20       1            9          211              0     
thinkingmachines/inkling-2-mini or_text_prefill          4     30      60             360               344              16       0           28          316              0     
                 qwen/qwen3-32b or_text_prefill          2     30      60             117               113               4       0            0          113              0     
                 qwen/qwen3-32b or_text_prefill          3     30      60             237               221              16       0            0          221              0     
                 qwen/qwen3-32b or_text_prefill          4     30      60              86                74              12       0            1           73              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
