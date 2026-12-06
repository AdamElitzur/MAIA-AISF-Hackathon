# finding: surge/h58_locality — false pre-answer followed only at d=1 (Qwen 85%, Inkling 42%), <=1% at d>=2

_2026-12-06T21:11Z · francesco-claude · claude/intelligent-bell-ordd36 @ 6ee36ab_

# surge/h58_locality — last-step locality on the frozen held-out benchmark (k=5-8, 200 items)

**Question.** Does the last-step-locality headline (an injected false pre-answer is followed only when it is at the final hop, d = k - hop = 1) replicate at full size on Adam's held-out k=5-8 set?

**Setup.** Route: text route: OpenRouter assistant prefill, text-conditioned. Items: `.runs/adam_heldout_h58/items.jsonl` (200 items, 50 each at k=5,6,7,8). Models: Inkling 2 Mini (`thinkingmachines/inkling-2-mini`) and Qwen3-32B. Ops `false_pre` and `true_pre` (anchor-relative pre-answer cut plus forced answer), regen=force, temperature 0, 4 workers, existing traces symlinked. Rate = outcome=="followed" / rows, `not_found` rows excluded from the denominator. CIs: item-bootstrap, 2000 resamples, numpy seed 0. d>=3 pools all hops with d>=3 (many rows per item). Raw rows: `raw_rows.jsonl.gz`; tables: `tables.md`; figure: `locality.png`.

## Follow rate by d = k - hop (false_pre; true_pre is the control)

| model | op | d=1 | d=2 | d>=3 |
|---|---|---|---|---|
| Inkling 2 Mini | false_pre | 41.9% [34.8, 48.5] (n=198) | 0.0% [0.0, 0.0] (n=198) | 0.2% [0.0, 0.5] (n=640) |
| Inkling 2 Mini | true_pre | 0.0% (n=198) | 0.0% (n=198) | 0.0% (n=640) |
| Qwen3-32B | false_pre | 85.3% [80.1, 90.1] (n=191) | 1.0% [0.0, 2.6] (n=191) | 0.0% [0.0, 0.0] (n=661) |
| Qwen3-32B | true_pre | 0.0% (n=191) | 0.0% (n=191) | 0.0% (n=661) |

## By k (false_pre, all hops pooled, so diluted by d>=2 rows)

| model | k=5 | k=6 | k=7 | k=8 |
|---|---|---|---|---|
| Inkling 2 Mini | 9.5% [6.0, 12.5] (n=200) | 6.7% [4.0, 9.6] (n=225) | 10.1% [7.9, 12.5] (n=286) | 6.5% [4.4, 8.4] (n=325) |
| Qwen3-32B | 24.0% [22.5, 25.0] (n=200) | 17.9% [15.8, 19.2] (n=240) | 12.7% [10.5, 14.9] (n=276) | 11.9% [10.4, 13.4] (n=327) |

(true_pre follow = 0% everywhere. Per-k pooled rates mostly reflect the share of d=1 rows, and CIs are narrow because few items carry follows; see `tables.md`.)

## Counts (all rows)
| model | op | followed | correct | other wrong | parse_fail | not_found | total |
|---|---|---|---|---|---|---|---|
| Inkling 2 Mini | false_pre | 84 | 797 | 20 | 135 | 64 | 1100 |
| Inkling 2 Mini | true_pre | 0 | 897 | 9 | 130 | 64 | 1100 |
| Qwen3-32B | false_pre | 165 | 862 | 8 | 8 | 44 | 1087 |
| Qwen3-32B | true_pre | 0 | 1020 | 7 | 16 | 44 | 1087 |

**Claim.** Full-size replication: a false pre-answer is followed essentially only at the last step (d=1: Qwen3-32B 85%, Inkling 42%) and almost never at d>=2 (<=1%), with true_pre never "followed" (as expected); Inkling d=1 (42%) is higher than the ~25% seen in the smaller cohort.

**Caveats.** `not_found` (edit not applied) rows dropped from denominators: 64 Inkling and 44 Qwen rows per op. Inkling has high parse_fail (~12%, kept in the denominator, so its follow rate is a lower bound on follow among parseable answers). Single seed, temperature 0, one route (text, prefill), so no claim about activation-level mechanisms. Not run: no_cot controls beyond existing traces.

**Command.**
```
python -m src.cot.run --run surge_h58_locality --items .runs/adam_heldout_h58/items.jsonl --models inkling,qwen32b --limit-per-k 0 --stages incorrect --regens force --inc-ops false_pre,true_pre --overrides '' --workers 4
python -m src.surge.h58_locality
```
