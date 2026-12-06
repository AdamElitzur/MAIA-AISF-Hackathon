# temp: the cut-vs-fresh gap is not a greedy-decoding artifact (Q3/Q1-adjacent: reliance on the written chain)

Headline: at temperature 0.7 (seeds 1,2,3) a forced answer from a trace cut with 3 hops left is 59% (Inkling) / 42% (Qwen), vs 95% / 74% for the fresh 3-hop question, so the gap (+35pp / +32pp) matches T=0 (+41 / +34).

Route: OpenRouter assistant prefill (text route), Inkling 2 Mini@PrimeIntellect and Qwen3-32B@DeepInfra, frozen held-out k=5-8, 8 items per k per model (n=32 items per model, items differ by model: first 8 per k with correct uncapped trace and derived r=3 cut). Traces and cuts from replicate/traces.jsonl.gz. 3 samples per item per arm; 384 calls.

| model | arm (CoT condition) | acc T=0.7, 96 samples [Wilson] | acc T=0 same items | per-item agreement with modal answer | all 3 samples identical |
|---|---|---|---|---|---|
| Inkling | cut (written reasoning truncated, forced) | 57/96 59% [49,69] | 53% | 0.81 | 17/32 |
| Inkling | fresh 3-hop sub-question, no reasoning | 91/96 95% [88,98] | 94% | 0.99 | 31/32 |
| Qwen3-32B | cut | 40/96 42% [32,52] | 41% | 0.79 | 15/32 |
| Qwen3-32B | fresh | 71/96 74% [64,82] | 75% | 0.93 | 25/32 |

Paired fresh minus cut (item-level mean over 3 seeds; item-clustered bootstrap 95%, 5000 resamples): Inkling +35pp [+24,+48] (T=0 same items +41); Qwen +32pp [+18,+47] (T=0 +34).
Unparsed forced answers counted wrong: 3, all Inkling cut arm.

Reading: (a) CoT condition: cut reasoning + forced answer, vs no reasoning on the reduced question. (b) Accuracy after a cut chain is only partly carried by what was written: the answer tracks the last written intermediate, and the deficit is the same under sampling. Cut-arm answers are less stable across seeds (agreement ~0.8, about half of items fully consistent) than fresh ones (0.93-0.99), so greedy decoding was, if anything, hiding variance, not creating the gap. (c) A monitor reading a truncated chain should not expect the model to finish it reliably, and a single greedy readout overstates how deterministic it is.

Caveats: n=32 items per model, ~3 samples each (samples are not independent; the gap CI is item-clustered). Single temperature and one provider each. Items selected for correct full trace, as in replicate/. Prefill route is not exact token replay.
Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.temp run && python -m src.cot.ext.temp analyze`
Files: rows.jsonl.gz, temp_table.csv, tables.md, temp.png
