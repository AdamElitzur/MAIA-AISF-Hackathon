# FACTSIZE: fact-list size costs accuracy only when the question starts mid-chain, and only without written reasoning (Qwen3-32B)

Question bearing: Q1/Q2 (what written reasoning buys). Route: text route (OpenRouter), temperature 0, 30 items k=6-8 (5 synthetic_hard + 5 frozen per k). Facts shuffled with a fixed per-item seed; smaller lists are subsets in the same order. Calls: 430, 0 errors, 0 unparsed.

## A. Question from the chain start (chain[0] -> chain[3]); no reasoning vs reasoning, n=30 per cell, Wilson 95%
| facts | #facts | Inkling@PrimeIntellect | Qwen3-32B@DeepInfra |
|---|---|---|---|
| needed (levels 1-3) | 12 | 30/30 [89,100] | 30/30 [89,100] |
| +1 hop/chain | 16 | 29/30 [83,99] | 30/30 [89,100] |
| +2 | 20 | 29/30 [83,99] | 30/30 [89,100] |
| +3 | 24 | 30/30 [89,100] | 29/30 [83,99] |
| full list (k=6-8) | ~28 | 29/30 [83,99] | 29/30 [83,99] |
| full list, WITH written reasoning (10 items) | ~28 | 10/10 [72,100] | 10/10 [72,100] |
Trend (no reasoning): Inkling slope -0.3 pp per +8 facts [-2.9,+2.0] (item bootstrap), sign test p=0.86; Qwen -2.6 pp [-5.8,0.0], p=0.11 (t), 0.36 (sign). Clean null: a chain-start 3-hop question is answered without reasoning at ~97-100% at every list size. The 10 reasoning items were also 10/10 without reasoning, so they cannot show a removal effect here.

## B. Supplement: question starts MID-chain (chain[3] -> chain[6]); Qwen3-32B only, no reasoning
| facts | #facts | acc, Wilson 95% |
|---|---|---|
| needed (levels 4-6) | 12 | 28/30 93% [79,98] |
| +1 level | 16 | 26/30 87% [70,95] |
| +3 levels (1-6) | 24 | 23/30 77% [59,88] |
| full list | ~30 | 11/20 55% [34,74] (k=7,8 only) |
Needed-only vs +3: discordant 6 vs 1, exact sign p=0.125 (n=30). Needed-only vs full: 7 vs 0, p=0.016 (n=20 items). Monotone decline of ~38 pp across the dose, though the intervals overlap pairwise.

## Reading (CoT)
- Without written reasoning, answer accuracy depends on how many irrelevant facts sit in the prompt, but only for a model that must locate the starting entity mid-chain (Qwen, B); at chain start (A) there is no size effect. This is consistent with relorder (Qwen full 74% vs needed 96%, mostly at j>0).
- Not tested: whether written reasoning removes the size effect in B (the reasoning arm used chain-start items, ceiling at 10/10). Inkling mid-chain not run (budget).
- Monitor consequence (inference): the reasoning text is where the retrieval is written out; when an immediate answer is wrong at large fact lists, the failure is retrieval/distraction, not a missing hop, so a cut or removed trace should be expected to hurt more in long-context items.
Caveats: n=30 items (20 at full in B, k=6 excluded by dedup), cohorts k=6-8 pooled across synthetic and frozen; trend tests on items, not rows; Inkling B missing.

Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.factsize run && python -m src.cot.ext.factsize analyze && python -m src.cot.ext.factsize_mid run && python -m src.cot.ext.factsize_mid analyze`
Files: tables.md, tables_mid.md, by_size.csv, rows.jsonl.gz, rows_mid.jsonl.gz, fig_factsize.png
