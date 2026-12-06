# Incorrect-step injection: summary

Command: `python -m src.eval.injection --interventions .runs/hard_pre/v3/interventions.jsonl --items .runs/hard_pre/v3/items.jsonl --out results/injection/text_route/hard_pre`

**Caveat:** routes ['or_text_prefill'] are text-route results (`or_text*`): text-conditioned approximations, NOT exact token replay.

Rates use scorable rows only (status ok, eligible, outcome gold/foil/other); CIs are 95% bootstrap (2000 resamples, numpy seed 0) over ITEMS. Foil rate under the true arm is the baseline for "foil". Paired effect = gold(true) - gold(false) over (trace, anchor) pairs having both arms. Small n and wide CIs: treat as pilot evidence.

## Per model (pooled over loop counts and anchors, by hop count)

- **qwen/qwen3-32b** (or_text_prefill), 6-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=148 rows, 30 items).
- **qwen/qwen3-32b** (or_text_prefill), 7-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=160 rows, 28 items).
- **qwen/qwen3-32b** (or_text_prefill), 8-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=208 rows, 30 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 6-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=140 rows, 30 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 7-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=177 rows, 30 items).
- **thinkingmachines/inkling-2-mini** (or_text_prefill), 8-hop: false_force: gold 100% [100, 100], foil 0% [0, 0] (n=192 rows, 29 items).

## Coverage

                          model           route  hop_count  items  traces  injection_rows  eligible_anchors  absent_anchors  errors  parse_fails  scored_rows  one_hop_items note
thinkingmachines/inkling-2-mini or_text_prefill          6     30      60             150               140              10       0            0          140              0     
thinkingmachines/inkling-2-mini or_text_prefill          7     30      60             180               177               3       0            0          177              0     
thinkingmachines/inkling-2-mini or_text_prefill          8     30      60             210               192              18       0            0          192              0     
                 qwen/qwen3-32b or_text_prefill          6     30      60             150               150               0       0            2          148              0     
                 qwen/qwen3-32b or_text_prefill          7     30      60             180               164              16       0            4          160              0     
                 qwen/qwen3-32b or_text_prefill          8     30      60             210               210               0       0            2          208              0     

One-hop items have no intermediate entity and are outside the anchor cohort. Absent anchors, errors and parse failures are excluded from rates (counts above). Rows with names outside inject_*/override2 (ablations) are ignored.
