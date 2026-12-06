# Re-anchoring in the models' own CoT (REANCHOR, round 5) — bears on Q2, qualifies the re-anchoring explanation

**Headline: the models' own bookkeeping sentences (restating the question or the remaining task) are common but not load-bearing — deleting them from a cut trace never hurts the forced answer (Inkling ±0-2pp, Qwen +17pp at 3 hops left), while deleting written lookups does hurt Inkling (-19pp); only Qwen writes a re-anchoring sentence when it resumes after a cut, and it restates the current entity, not the reduced question.**

Route: text route (OpenRouter assistant prefill, NOT exact token replay). Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra, T=0. Cohort: synthetic fixtures (k=5-8, 30 items/k). CoT condition: the model's OWN correct full trace, derived cut (prefix names chain[1..j], nothing later), edited as below, then forced answer ("Therefore, the final answer is: Answer:").

## 1. How much of the own CoT is bookkeeping? (no calls; full written reasoning before the answer entity; correct traces only)
Rule: LOOKUP = names chain entities j and j+1; BOOKKEEPING = no new chain entity + task language (question/need/find/next/step/...); OTHER = rest.
| model | k | traces | sentences: LOOKUP / BOOKKEEPING / OTHER | words: LOOKUP / BOOKKEEPING / OTHER |
|---|---|---|---|---|
| Inkling | 5 / 6 / 7 / 8 | 30 each | 13/20/67 · 32/20/49 · 42/28/30 · 50/27/23 % | 16/15/69 · 47/13/40 · 58/18/25 · 63/17/20 % |
| Qwen | 5 / 6 / 7 / 8 | 30 each | 29/56/15 · 12/46/42 · 16/37/47 · 29/29/42 % | 29/59/12 · 14/67/19 · 19/56/25 · 31/45/24 % |
k=1-4 and the frozen cohort (Adam's items, 20/k) are in `sentence_classes.csv` (same pattern: Qwen 30-60% bookkeeping, Inkling 15-30%).
Hand-check of 20 rule labels (`handcheck_sample.csv`): 15/20 agree. BOOKKEEPING 5/8 (3 are filler/meta, e.g. "Let's parse facts."), LOOKUP 6/6, OTHER 4/6 (missed: "So the country we're interested in is X", "Now, who invented the Wexmoic script?"). So the class is noisy at the edges: it over-includes filler and misses some re-posings.

## 2. Deleting own bookkeeping vs own lookups (1,400 new forced-answer calls; units = derived cuts containing >=1 bookkeeping sentence)
Paired difference vs the original cut, item-clustered bootstrap 95% CI (one trace per item per model). Cells: Wilson 95% CI in `arms.csv`.
| model | hops left | n | original cut | bookkeeping deleted | earlier-hop lookups deleted (word-matched) | bookkeeping kept, only last lookup |
|---|---|---|---|---|---|---|
| Inkling | 1 | 96 | 90/96 (94%) | 90/96, +0pp [-3,+3] | 89/96, -1pp [-3,0] | 81/96, **-9pp [-17,-2]** |
| Inkling | 3 | 95 (84, 82) | 61/95 (64%) | 63/95, +2pp [-5,+10] | 58/84, +6pp [0,+12] | 36/82, **-20pp [-29,-11]** |
| Qwen | 1 | 113 (104) | 111/113 (98%) | 111/113, 0pp [0,0] | 102/104, -2pp [-5,0] | 102/104, -2pp [-5,0] |
| Qwen | 3 | 113 (100) | 51/113 (45%) | 70/113, **+17pp [+8,+26]** | 45/100, -3pp [-12,+6] | 45/100, -3pp [-12,+6] |
Words removed (mean): bookkeeping 30 (Inkling) / 101-121 (Qwen); matched lookup control 30-31 (Inkling) / 36-60 (Qwen) — Qwen's control is under-matched because it has few earlier lookup sentences. For Qwen the two lookup arms produce identical prefixes (its last lookup is the cut sentence itself) and were called once. Exclusions: derived cuts with no bookkeeping sentence were not run; the lookup arms have smaller n where a cut has no earlier-hop lookup sentence to delete (Inkling 3-left 84 and 82 of 95; Qwen 104/100 of 113); 2/1,400 unparsed (counted wrong); 0 API errors. Frozen cohort: only 3 units fit the budget, not reported.
Inference (not tested separately): in 105/113 Qwen units the bookkeeping includes a restatement of the ORIGINAL k-hop question (a 'question/asking' sentence naming the start entity; Inkling 0/95); deleting it likely removes a pull back toward the start of the chain, which fits the established result that re-posing the REDUCED question helps.

## 3. Does the model re-pose the question when it resumes after a cut? (existing rows, `mechanism/` cont_full, synthetic k=5, 3 hops left, <=100 new tokens)
First new sentence after the cut: Qwen BOOKKEEPING 18/52, task/question language 17/52, a bookkeeping sentence before the next entity in 32/52 (typically "So the country in question here is X." — restates the CURRENT entity, not the reduced question). Inkling 0/50 bookkeeping: its first sentence is a fact line (40/50 LOOKUP, 10/50 copied facts). Both then finish correctly (Inkling 45/50, Qwen 52/52), so resuming works with or without a re-posing sentence.

## What this means for CoT reliance (Q2) and monitoring
- (a) Edited own-CoT cuts; (b) the answer depends on the written lookups (the entity record), not on the written restatements of the task: removing bookkeeping words is like the harmless random word deletion already established, removing lookups is not; (c) a monitor can ignore restatement/planning text — the content that carries the computation is the written fact chain, and that is where a check should look (consistent with the quotecheck monitor result).
- The rescue from OUR inserted reduced-question sentence is therefore not something the models already do for themselves: natural bookkeeping restates the full question (Qwen) or is absent (Inkling). Qualifies "re-anchoring": the helpful ingredient is a correct reduced question, not bookkeeping in general.
Caveats: rule classifier ~75% agreement on 20; Qwen word-matching imperfect (control removes ~1/3 as many words); one cohort; text route only; Inkling 1-left last-lookup arm also deletes the hop that introduced chain[j-1].

Reproduce: `OPENROUTER_API_KEY=... python -m src.cot.ext.reanchor classify && python -m src.cot.ext.reanchor run --budget 1400 && python -m src.cot.ext.reanchor analyze` (rows also in `rows.jsonl.gz`). Figure: `fig_reanchor.png`.
