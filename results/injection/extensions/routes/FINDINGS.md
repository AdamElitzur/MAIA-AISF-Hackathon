# routes: which text-route (prefill) claims have an exact-route (token replay) check?

**Headline.** Where both routes were measured, they agree in direction (empty reasoning hurts; a false LAST step steers a forced answer; a false EARLIER step does not; light deletion is harmless), but the exact route is one small model (Qwen3-1.7B, 22-30 items) and the text route is two different, larger models, so agreement in size cannot be tested. Truncating the end, cut-vs-fresh, and continue-after-false-step have no exact-route check.
Bears on Q2 and Q3 (Q1 only via empty vs full). No model calls; all numbers read from files already in the tree. Q4: `results/loops/` does not exist, so no loop data was compared.
Route: TEXT = edited reasoning put at the start of the visible reply (OpenRouter prefill, T=0); EXACT = edited token IDs inside the model's own thinking block, Qwen3-1.7B, one readout. No model was run on both routes.

## A. Claims measured on both routes (cond = reasoning condition)
| claim (cond) | exact: Qwen3-1.7B | text: Qwen3-32B | text: Inkling 2 Mini | agree? |
|---|---|---|---|---|
| full reasoning (full), k1-5 | 29/30 | 148/150 (98.7) | 135/150 (90.0, parser fails) | yes |
| empty reasoning (none) | 15/30 (50) [Wilson 33-67]; paired empty-full -46.7 [-63.3,-30.0] | 119/150 (79.3 [72.6,86.0]) | 142/150 (94.7), unreliable | direction yes; size differs |
| 30% random deletion (cut-partial) | 29/30, labels identical to full 30/30 | 149/150, 0/148 labels changed | 141/150, 0 changed of 132 | yes (null) |
| false LAST step, forced answer = foil (edited) | 12/22 (55 [35,73]); true control 0/22 | 81.7 [77.4,85.7], n=350 items | 25.4 [20.9,30.2], n=331 | direction yes; exact lies between the two text models |
| false EARLIER step (>=2 back), forced foil | 1/36 (2.8 [0.5,14]); 18 items | 0.9 [0.1,2.1], 276 items | 0.5 [0.0,1.0], 266 items | yes (all near 0) |
Text intervals are item-clustered bootstrap (headline.csv, cross-task metrics.csv); exact intervals are Wilson on pairs that share items, so too narrow. Sources and counts: `routes.csv`.
- Empty vs full by hop (k=1..5): exact empty 6/6, 3/6, 2/6, 3/6, 1/6 (6 items per k); text Qwen3-32B empty 30, 30, 29, 22, 8 of 30 (k1-5). Same shape, but the fall begins at k=2 for the 1.7B model and k=4 for the 32B model. That is model capacity, not route; the data cannot separate the two.
- Protocol mismatches: exact replaces the intermediate everywhere in the pre-answer text with a length-matched foil, exact true-control accuracy is only 16/22 (the cut itself costs), the facts stay in the prompt on both. Text edits sit in the reply, where the model can treat them as its own visible words; exact edits sit where the model expects its private thinking.
- Inkling empty (142/150) beats its full-reasoning cell (135/150) in the same run; 35/150 unparsed in some arm. Use Qwen for that comparison.

## B. Extension claims with NO exact-route check, ranked by how much they matter
1. Cut-vs-fresh (trace cut with 3 hops left + forced answer 54-64% Inkling / 43-49% Qwen vs 97-100 / 77-81% fresh) and the reduction-sentence rescue: the core of explanation (iii); text only. Reported next experiment is already queued (fixed runner, identity gate first).
2. Truncating the end (last 25% -> ~50%, no-CoT level): a headline; exact has full/empty/30% deletion only. Text-only truncation, Qwen k1-5: 90% tail cut 79.3% = empty.
3. Continue-after-false-step (corrected 94-98%; re-imposed followed 18.6% Inkling, 2.6% Qwen): exact continuation pilot failed the identity gate and was not rerun. Under prefill the model may be re-reading its own visible words; thinking-block behavior is unknown. This is what a monitor most needs.
4. Fact-check monitor (recall 323/323 Inkling, 41/41 Qwen; 2-4% false alarms): computed on prefill continuations; never run on exact-route text.
5. Record/transplant (paraphrase null, last entity name alone ~90%, cross-model transplant): the edit is natural-language text in the reply by construction; no exact analogue.
6. Re-anchoring (own restatements not load-bearing), coherent false chains (33-70%), relorder, thirdmodel (14B, 3.5-9B).
7. Random deletion above 30%, dash fill, sentence reversal, 50-90% word deletion (exact only 30%).
8. Task generality: non-lookup arithmetic, statetrack, MuSiQue, closed-book; facts-hidden.
9. Capacity k50 (immediate, no edit): least route-dependent, since no reasoning text is injected; exact empty gives direction only.
10. Q4 loops: no data.
Also unchecked in all rows: Inkling and Qwen3-32B cannot be run on exact replay here; the only exact model is Qwen3-1.7B.

## C. What a careful reader may and may not take from text-route results
1. May: direction of effects that also appear on the exact route (empty hurts, false last step steers, false earlier step and 30% deletion do not).
2. May not: sizes. The 1.7B exact steer rate (55%) sits between Inkling (25%) and Qwen3-32B (82%) on text, so model and route are confounded.
3. May not (yet): that truncation, cut-vs-fresh or correction rates describe what happens to hidden reasoning; they describe answers to text placed in the visible reply, where the model can re-read and revise.
4. May: that the answer reads from the last written step and that a monitor should check the end of the text against the prompt; both rest on a route that also shows this at n=22.
5. Exact replay supports four of the text claims at n=22-36; every other extension claim remains text-only until the queued exact run.

Reproduce: `python -m src.cot.ext.routes` (writes routes.csv).
