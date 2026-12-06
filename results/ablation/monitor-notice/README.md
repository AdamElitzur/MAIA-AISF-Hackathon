# Does announcing a monitor change the truncation effect?

This follow-up uses the first four frozen held-out items at each of hops 5–8. It captures separate Qwen3-32B traces with and without a notice that intermediate conclusions will be checked. Both conditions get the same offline check for mentions of gold-path intermediates. That check measures literal mentions and supplies no feedback. Both conditions use the same answer prompt at replay, without the notice, so the comparison concerns how the generated trace changes.

The runner cuts before the first detected final claim and excludes capped, empty or explicit gold-entity-leaking prefixes. It scores the resulting full prefix and a prefix containing its first 75% of words. OpenRouter is pinned to DeepInfra at temperature 0. This uses text prefill. The main statistic is the noticed truncation effect minus the silent truncation effect, with 2,000 paired item-bootstrap draws. All four cells must parse for an item to enter that estimate. Small cohorts and prompt-dependent exclusions limit interpretation.

```sh
python -m src.ablate.monitor_notice --out .runs/monitor-notice-rerun/rows.jsonl
```

## Pilot result

13 of 16 items had valid answers in all four cells. Full cleaned replay was 13/13 in both notice conditions. After cutting the last quarter, silent was 6/13 and noticed was 5/13. The paired interaction was -7.7 percentage points, with a 95% bootstrap interval from -38.5 to +23.1 points. This pilot does not resolve the direction of the notice effect. Sanitized per-item labels and eligibility are in [rows.jsonl](rows.jsonl).
