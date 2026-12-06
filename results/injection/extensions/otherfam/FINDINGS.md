# otherfam: cut-vs-fresh on a non-Qwen/Inkling reasoning model

**Headline:** on z-ai/glm-4.5-air (a different family) a reasoning trace cut with 3 hops left and then forced to answer gets 14/40 (35%), while the same remaining 3 hops asked fresh get 29/40 (73%): fresh minus cut +38pp [+22,+55] (paired, item-clustered bootstrap). The answer reads the last written intermediate and is not carried by the earlier written hops. Bears on Q1/Q2; supports the established explanation.

Route: text route (OpenRouter assistant prefill, not exact replay), z-ai/glm-4.5-air (provider Z.AI), T=0, frozen held-out items data/items.jsonl k=5-8, 10 per k (n=40 items). Derived cuts only. Full-trace cap 12000 tokens.

## Prefill probes (2 calls each, half word "Par")
- glm-4.5-air: PASS, continued mid-word ("is.").
- glm-4.7-flash (Cloudflare, only provider): FAIL, restated the whole sentence. Excluded. Not run.
- gpt-oss-20b: reasoning cannot be disabled (HTTP 400 "Reasoning is mandatory"), so the cut+forced, no-reasoning and fresh arms cannot be built. Not run. Untested, not a null.

## Results (glm-4.5-air, n=40 items)
| Reasoning condition | Accuracy |
|---|---|
| (c) full reasoning, uncapped traces | 40/40 (0 capped, 0 wrong) |
| (d) no reasoning, k=5-8 (chance 25%) | 9/40 (k5 4/10, k6 2/10, k7 1/10, k8 2/10) |
| (a) cut, 3 hops left + forced answer | 14/40 (35%, Wilson [22,51]); 11 outputs unparsed, counted wrong |
| (b) same 3 hops fresh, no reasoning | 29/40 (73%) |
| (a) cut, 2 hops left + forced | 27/40 (68%); 10 unparsed |
| (b) fresh 2 hops | 40/40 (100%) |
| reduction sentence alone, 3 / 2 left | 24/40, 37/40 |

Paired fresh minus cut (all 40 items, unparsed = wrong): 3 left +38pp [+22,+55]; 2 left +32pp [+18,+48]. Reduce minus cut: +25pp [+10,+40] and +25pp [+12,+40].
Caveat on the above: unparsed cut outputs (the model begins re-reasoning instead of answering) are scored wrong. Restricting to items where the cut output parsed: 3 left n=29 cut 14 vs fresh 22, +28pp [+10,+48]; 2 left n=30 cut 27 vs fresh 30, +10pp [0,+23]. So the 3-left gap holds; the 2-left gap is mostly non-compliance with the forced readout.

## What it says about CoT reliance
(a) Full reasoning ~100%, no reasoning near chance (9/40, 22%): the answer depends on the written reasoning. (b) Cut at 3 left: accuracy drops far below what the model does when the remaining hops are posed directly, so the written earlier hops are not used by the forced answer; it needs the remaining hops to be re-posed. (c) For a monitor: a trace that looks half-complete does not show the answer is determined by what is written; reading only the last written entity predicts the forced answer, as for Inkling and Qwen.

## Caveats
n=40 items, one model/provider, text route. Table labels "thirdmodel_15_per_k" in by_condition.csv/tables.md come from the reused code; this cohort is 10 per k. Cut accuracy at 3 left is also hit by unparsed outputs. Not pooled with other cohorts.

## Reproduce
`OPENROUTER_API_KEY=placeholder python -m src.cot.ext.otherfam run --models z-ai/glm-4.5-air --threads 6 && python -m src.cot.ext.otherfam analyze --models z-ai/glm-4.5-air` (about 280 calls plus 40 traces). Files: by_condition.csv, tables.md, fig_thirdmodel.png, rows.jsonl.gz, traces.jsonl.gz, code src/cot/ext/otherfam.py (wrapper over thirdmodel.py).
