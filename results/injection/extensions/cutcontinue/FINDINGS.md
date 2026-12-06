# cutcontinue: the cut-vs-fresh deficit disappears if the model may keep writing

Headline: a trace cut with 3 hops left gives 51% with a forced answer, but 99% when the model is allowed to keep reasoning (<=700 tokens); full original reasoning gives 100%. The deficit is a property of answering before the remaining hops are written, not of the cut text being unusable.

Route: text route (OpenRouter prefill, NOT exact replay), temperature 0. Frozen held-out items (data/items.jsonl) k=5-8, first 12 per k; traces from replicate/traces.jsonl.gz (finished, parsed traces with a derived cut at j=k-3; 82 of 96 model-items qualified: Inkling 38, Qwen 44; the rest had no derived cut). Cohorts not pooled in the paired rows; "both" is shown for convenience only.

| model@provider | n | (a) cut+forced | (b) cut+continue | (c) full trace | b-a (paired, item bootstrap) | b-c |
|---|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect | 38 | 22/38 = 58% [42,72] | 37/38 = 97% [87,100] | 38/38 = 100% [91,100] | +39pp [+24,+55] | -3pp [-8,0] |
| Qwen3-32B@DeepInfra | 44 | 20/44 = 45% [32,60] | 44/44 = 100% [92,100] | 44/44 = 100% [92,100] | +55pp [+41,+68] | 0pp [0,0] |
(single cells Wilson 95%; paired differences item-clustered bootstrap, 4000 resamples.)

What the continuation writes (b): further hops written (chain entities j+1..k mentioned) 3.0 of 3 on average; final entity reached in 82/82. Resumes at the next entity (or restates the cut entity then the next): 60/82 (Inkling 28, Qwen 32); restarts from hop 1: 2/82 (Inkling only); other order (mostly re-lists the chain or mentions earlier entities first, not a restart of derivation): 20/82. Words written: mean 162 (Inkling), 304 (Qwen). Answer appeared inside the continuation in 81/82 (1 needed a forced readout).

CoT meaning: (a) cut reasoning + no further writing, answer ~ chance-to-half; (b) cut reasoning + more writing, answer ~ full. The answer depends on the written chain being completed: the model does not need to redo the work, it needs to write the remaining hops. For a monitor: when reasoning is truncated mid-chain, the final answer is not predictable from the visible text alone; the missing hops are written after the cut and the answer follows them.

Caveats: (c) is the model's own correct-or-not full trace, 100% here because baseline accuracy is ~100% on these items; no cohort where (c) is hard. Only derived cuts at 3 hops left (Inkling k=5 has few). The continuation cap (700 tokens) was enough in all but 1 case. Not a leak: continuing sees the same prefix as forcing. Underpowered for a small b-c difference (Inkling 1 miss).

Reproduce: OPENROUTER_API_KEY=placeholder python -m src.cot.ext.cutcontinue run && python -m src.cot.ext.cutcontinue analyze
Files: summary.csv, rows.jsonl.gz, fig_cutcontinue.png, src/cot/ext/cutcontinue.py
