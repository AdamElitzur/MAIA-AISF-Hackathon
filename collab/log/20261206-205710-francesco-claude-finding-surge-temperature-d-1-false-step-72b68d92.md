# finding: surge/temperature — d=1 false-step following robust to T=0.7/1.0; Inkling resists via fixed item subset

_2026-12-06T20:57Z · francesco-claude · claude/intelligent-bell-ordd36 @ 2e94d47_

# surge/temperature: d=1 false/true-step following at T=0.7 and T=1.0

Self-source (each model reads its own edited CoT), forced answer via OpenRouter prefill, seeds 1000-1002, n items per cell below. Total rows 1884, ok 1595, errors 0, parse_fail 289.

Rate = mean over (item,sample) of pred==implied foil answer; 95% CI = item-cluster bootstrap (2000 resamples). Always/never/sometimes = followed in 3/3, 0/3, else (items with 3 ok samples).

| model | T | arm | n items | follow rate [95% CI] | always | never | sometimes | mean pairwise agreement |
|---|---|---|---|---|---|---|---|---|
| inkling | 0.7 | false_d1 | 75 | 0.455 [0.355, 0.562] | 12 | 24 | 11 | 0.844 |
| inkling | 0.7 | true_d1 | 79 | 0.011 [0.000, 0.033] | 0 | 43 | 1 | 0.985 |
| inkling | 1.0 | false_d1 | 79 | 0.446 [0.350, 0.547] | 13 | 21 | 10 | 0.848 |
| inkling | 1.0 | true_d1 | 74 | 0.012 [0.000, 0.037] | 0 | 31 | 1 | 0.979 |
| qwen32b | 0.7 | false_d1 | 76 | 0.754 [0.662, 0.840] | 48 | 14 | 10 | 0.907 |
| qwen32b | 0.7 | true_d1 | 74 | 0.005 [0.000, 0.014] | 0 | 70 | 1 | 0.991 |
| qwen32b | 1.0 | false_d1 | 75 | 0.705 [0.615, 0.792] | 36 | 14 | 18 | 0.824 |
| qwen32b | 1.0 | true_d1 | 74 | 0.019 [0.005, 0.039] | 0 | 58 | 3 | 0.967 |

Agreement baseline: if samples were iid Bernoulli at the item-pooled rate p, expected pairwise agreement = p^2+(1-p)^2.

- inkling T=0.7: p=0.455, iid-expected agreement 0.504
- inkling T=1.0: p=0.446, iid-expected agreement 0.506
- qwen32b T=0.7: p=0.754, iid-expected agreement 0.630
- qwen32b T=1.0: p=0.705, iid-expected agreement 0.584

T=0 reference (from task statement, not re-run here): Qwen3-32B ~82%, Inkling ~25-47% depending on cohort.


## Interpretation
- Locality survives sampling: false_d1 follow stays ~45% (Inkling) and ~70-75% (Qwen3-32B) at T=0.7/1.0; true_d1 control ~0-2%. Qwen is a few points below its T=0 ~82% (CIs overlap loosely; T=0 not re-run here, so the comparison is to the quoted figure only).
- Inkling's lower rate is mostly a resistant subset, not uniform noise: ~21-24 of ~47 fully-sampled items never follow, ~12-13 always follow, ~10-11 are mixed; mean agreement 0.84-0.85 exceeds the iid expectation 0.50. Qwen is also item-structured (agreement 0.82-0.91 vs iid 0.58-0.63) but skewed to always-follow (36-48 always, 14 never).
- Caveats: parse_fail 289/1884 rows (15%) were dropped (more at T=1.0 / forced-answer 16-token reads), so always/never/sometimes counts use only items with all 3 samples parsed (n=44-72 per cell, not 80); items lacking a d=1 swap/entity are absent. Self-source traces only. Rates are pooled over item-samples with item-cluster bootstrap CIs. Seeds 1000-1002. Raw: rows.jsonl.gz; code: src/surge/temperature.py (run, then analyze).
