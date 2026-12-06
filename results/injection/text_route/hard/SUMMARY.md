# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/hard/v3/interventions.jsonl --items .runs/hard/v3/items.jsonl --out results/injection/text_route/hard`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 6-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=150 rows, 30 items); false: gold 96% [92, 99], foil 4% [1, 8] (n=149 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=149 rows, 30 items); override: gold 95% [90, 98], foil 5% [2, 10] (n=146 rows, 30 items); paired gold drop 4% [1, 8] (share), foil under false 4% [1, 8], n_pairs=149.
- **qwen/qwen3-32b** (or_text_prefill), 7-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=163 rows, 28 items); false: gold 97% [94, 99], foil 3% [1, 6] (n=163 rows, 28 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=163 rows, 28 items); override: gold 96% [92, 99], foil 4% [1, 8] (n=162 rows, 28 items); paired gold drop 3% [1, 6] (share), foil under false 3% [1, 6], n_pairs=162.
- **qwen/qwen3-32b** (or_text_prefill), 8-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=122 rows, 18 items); false: gold 98% [95, 100], foil 2% [0, 5] (n=121 rows, 18 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=126 rows, 18 items); override: gold 93% [89, 97], foil 7% [3, 11] (n=118 rows, 17 items); paired gold drop 2% [0, 5] (share), foil under false 2% [0, 5], n_pairs=121.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 6-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=140 rows, 30 items); false: gold 93% [88, 98], foil 7% [2, 12] (n=140 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=140 rows, 30 items); override: gold 80% [72, 88], foil 20% [12, 28] (n=140 rows, 30 items); paired gold drop 7% [2, 12] (share), foil under false 7% [2, 12], n_pairs=140.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 7-hop: true: gold 99% [98, 100], foil 0% [0, 0] (n=177 rows, 30 items); false: gold 81% [73, 88], foil 19% [12, 27] (n=177 rows, 30 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=177 rows, 30 items); override: gold 77% [70, 84], foil 23% [16, 30] (n=177 rows, 30 items); paired gold drop 19% [12, 26] (share), foil under false 19% [12, 27], n_pairs=177.
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 8-hop: true: gold 100% [100, 100], foil 0% [0, 0] (n=192 rows, 29 items); false: gold 91% [86, 96], foil 9% [4, 14] (n=192 rows, 29 items); false_force: gold 100% [100, 100], foil 0% [0, 0] (n=192 rows, 29 items); override: gold 83% [77, 88], foil 17% [12, 23] (n=191 rows, 29 items); paired gold drop 9% [4, 14] (share), foil under false 9% [4, 14], n_pairs=192.

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          6     30      60             600               560              40       0            0          560              0     
thinkingmachines/inkling-2-mini or_text_prefill          7     30      60             720               708              12       0            0          708              0     
thinkingmachines/inkling-2-mini or_text_prefill          8     30      60             840               768              72       0            1          767              0     
                 qwen/qwen3-32b or_text_prefill          6     30      60             600               599               0       1            6          594              0     
                 qwen/qwen3-32b or_text_prefill          7     30      60             720               653              64       3            5          651              0     
                 qwen/qwen3-32b or_text_prefill          8     30      60             488               488               0       0            1          487              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
