# visible: cut-vs-fresh on two models whose reasoning is the visible reply

Headline: on llama-3.3-70b and phi-4, a trace cut with 3 hops left then forced to answer is far worse than the same 3 remaining hops asked fresh (+28pp and +55pp), so the half-written-chain deficit is not specific to Inkling/Qwen.

Route: text route, OpenRouter assistant prefill, T=0, reasoning flag off (visible step-by-step reply = reasoning; text before the final "Answer:" is the CoT). Prefill probe (2 calls, prefix "1. Apple\n2. Ban"): both models continued mid-word ("anas"), so prefill is honoured. Providers pinned: llama-3.3-70b@Groq, phi-4@DeepInfra.
Cohort: Adam's frozen data/items.jsonl, held-out, k=5-8, first 10 per k by `order` (n=40 items/model). Derived cuts only (prefix names chain[1..j], none later). All 40 traces/model uncapped and correct, so all 40 items have usable cuts at 3 and 2 left (0 exclusions, 0 unparsed).

| model | full reasoning (CoT) | no reasoning (k5-8) |
|---|---|---|
| llama-3.3-70b@Groq | 40/40 (Wilson 0.91-1.0) | 19/40 (0.33-0.63) |
| phi-4@DeepInfra | 40/40 (0.91-1.0) | 16/40 (0.26-0.55) |

| model | hops left | cut + forced answer | fresh question, no reasoning | fresh - cut, paired, item-clustered bootstrap 95% CI |
|---|---|---|---|---|
| llama-3.3-70b | 3 | 28/40 | 39/40 | +28pp [+15, +42] |
| llama-3.3-70b | 2 | 34/40 | 40/40 | +15pp [+5, +28] |
| phi-4 | 3 | 12/40 | 34/40 | +55pp [+38, +72] |
| phi-4 | 2 | 36/40 | 38/40 | +5pp [-5, +15] |

Bears on Q1/Q2. (a) Conditions: full written reasoning; reasoning cut mid-chain (forced answer); no reasoning. (b) Both models answer ~100% with full reasoning and ~chance-to-half without; a cut chain with 3 hops left recovers only 30% (phi-4) to 70% (llama) of what the same remaining hops asked fresh give, so the answer depends on the written steps being complete, and the partial chain does not carry what the fresh question does. Supports the established explanation on non-Qwen, non-Inkling, non-hidden-reasoning models. At 2 hops left the deficit shrinks (phi-4 null). (c) For a monitor: the visible text of a half-written chain is not a reliable read of what the model can answer; truncation at 3 hops left makes the answer unreliable, yet the reasoning looks coherent.

Caveats: n=40 per model, one run, items clustered by k (10/k); fresh arm has the full fact list as in earlier cohorts; one forced-answer template; no reduction arm; results at 2 left for phi-4 underpowered; llama pinned to Groq, phi-4 to DeepInfra.
Reproduce: OPENROUTER_API_KEY=placeholder python -m src.cot.ext.visible run && python -m src.cot.ext.visible analyze
Files: visible.csv, tables.md, fig_visible.png, traces.jsonl.gz, rows.jsonl.gz. Code: src/cot/ext/visible.py
