status: measured (extensions tab), route or_text_prefill (text-conditioned, NOT exact replay)
# Finishing a half-written chain is harder than a short question; one sentence re-posing the question recovers it (synthetic fixtures)
Cohort: `src/cot/fixtures/synthetic.jsonl` and `synthetic_hard.jsonl`, k=5-8, 30 items per k; Inkling 2 Mini@PrimeIntellect (3 passes) and Qwen3-32B@DeepInfra, temperature 0. Separate cohort from the frozen-item replication (`2019-cut-vs-fresh-frozen.md`); do not pool.
3 hops left unwritten, cut trace + forced answer vs fresh 3-hop sub-question (immediate): Inkling 65/105 vs 105/105, +38 pts [30, 48]; Qwen3-32B 55/113 vs 91/113, +32 [22, 43]. These Inkling cells include fact-list cuts; on derived cuts only the cut arm is 61/95.
Same cells, half the items (n=50 Inkling, 52 Qwen): cut 33/50, 23/52; restatement of the current entity only 37/50, 23/52; restatement + reduced question 48/50, 40/52; continue up to 100 tokens then answer 45/50, 52/52; fresh 50/50, 43/52.
Empty-prefix forced readout reproduces immediate accuracy (Inkling 28, 22, 10, 6, 5 of 30 at k=4-8 vs 28, 23, 14, 6, 6), so the readout is not the cause.
CI method: Wilson over rows for single cells; item-clustered bootstrap for paired differences.
Limits: reduction and continuation arms n=50-52 at 3 hops left only; restatement and reduction sentences are ours, not the model's; Inkling sentence-end cuts are a readout artifact (102/205 unparsed) and unused.
Files: `results/injection/extensions/mechanism/`, `results/injection/extensions/remaining_hops/` (correction table at the bottom of its FINDINGS.md), combined figure `results/injection/extensions/summary/fig_summary.png`.
Command: `python -m src.cot.ext.mechanism run` then `analyze`; figure `python -m src.cot.ext.summary`.
