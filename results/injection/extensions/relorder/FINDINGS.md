# RELORDER: the Qwen mid-chain shortfall is mostly fact-set size, not which relations are chained (Q2 confound)

Route: text route, immediate answer (`.no_cot`), T=0. Cohort: 42 items k=6-8 (7 synthetic_hard + 7 frozen heldout per k), every start j=0..k-3 -> 210 fresh 3-hop sub-questions per cell (j=5 only k=8, n=14; j=4 k=7-8, n=28). Options = the 4 chains' level-(j+3) entities, letters reshuffled. Unparsed answers: 0. No exclusions. 840 calls. Pruned j=0 is exactly a native 3-hop item.
Pooled over synthetic + frozen (cohorts differ only in wording; not separated, n too small).

Qwen3-32B@DeepInfra (Wilson 95% per cell; paired diff = item-clustered bootstrap, 4000 draws)
| start j (ends at) | full facts | pruned (12 facts) | pruned - full |
|---|---|---|---|
| 0 (language) | 36/42 86% [72,93] | 42/42 100% [92,100] | +14pp [+5,+26] |
| 1 (script) | 26/42 62% [47,75] | 41/42 98% [88,100] | +36pp [+19,+52] |
| 2 (inventor) | 35/42 83% [69,92] | 42/42 100% [92,100] | +17pp [+7,+29] |
| 3 (academy) | 26/42 62% [47,75] | 35/42 83% [69,92] | +21pp [+7,+38] |
| 4 (river) | 19/28 68% [49,82] | 28/28 100% [88,100] | +32pp [+14,+50] |
| 5 (mountain) | 13/14 93% [69,99] | 14/14 100% [78,100] | +7pp [0,+21] |
| all | 155/210 74% [67,79] | 202/210 96% [93,98] | +22pp [+15,+30] |
| j=k-3 (the old setup) | 31/42 74% [59,85] | 39/42 93% [81,98] | +19pp [+5,+33] |

Inkling 2 Mini@PrimeIntellect: full 198/210 94% [90,97], pruned 209/210 100% [97,100], diff +5pp [+2,+9]. Only dip: j=3 (academy) full 35/42 83%, pruned 42/42 100% (+17pp [+7,+29]). j=0 98%, all others >=95%.

Decomposition for Qwen (start j>0 vs native 3-hop = pruned j=0, 42/42; earlier native 29/30):
shortfall 29pp = fact-set size 24pp (pruned - full, j>0: 160/168 vs 119/168, CI +16 to +33) + relation identity 5pp (100% -> 95%, almost all of it from the "academy" end relation, 35/42 pruned) + ~0 residual (full j=0 86% already shows a size effect with identical relations: +14pp [+5,+26]).
Relation identity is weak: with 12 facts only the academy-ending sub-question is below 98%; the full-fact curve is non-monotone in j (62, 83, 62, 68), so there is no "later relations are harder" gradient. Inkling's shortfall is small (6pp) and mostly j=3.

Bears on Q2 (half-written chain): qualifies the explanation. Part of the 77-81% fresh-sub-question baseline for Qwen is the large fact set (more distractor facts), not the relations; so the cut-vs-fresh gap is not inflated by hard late relations, and the fresh baseline underestimates Qwen's capability with small prompts.
Caveats: confound of position with which items/k contribute (j=4,5 come only from k>=7); relation identity is inferred from a single pruned level with n=42/cell; "pruned" also shrinks the prompt but keeps all 4 chains, so it tests count of facts (24-32 vs 12) not chain structure; paired CI items are clustered by item, cells at the 100% ceiling have degenerate CIs. Inference label: the size explanation is not tested with intermediate fact counts.
Files: src/cot/ext/relorder.py, rows.jsonl.gz, by_position.csv, tables.md, fig_relorder.png.
Reproduce: OPENROUTER_API_KEY=placeholder python -m src.cot.ext.relorder run && python -m src.cot.ext.relorder analyze
