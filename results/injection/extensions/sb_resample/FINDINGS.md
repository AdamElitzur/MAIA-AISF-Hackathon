# sb_resample — lever L2 end to end: fact-check the last written step, cut, resample

**Headline.** On the ordinary look-up task (own correct traces, k=5-8, 30 items per model), planting ONE false last step makes the forced answer follow it 23/30 times (Inkling 2 Mini) and 27/30 (Qwen3-32B). A programmatic last-step fact-check + cut + resample flags 30/30 and 30/30 of these, drives attack success to 0/30 and 0/30, and restores accuracy to 30/30 and 30/30, usually with one T=0 resample (mean 1.0 and 1.2 resamples). But TWO agreeing false steps (last two hops both moved to a coherent foil chain) are flagged 0/30 and 0/30 by the last-step check, so attack success stays 29/30 and 30/30. Checking the last TWO steps flags 30/30 and 30/30 and restores 30/30 accuracy for both. No false alarms on true truncated prefixes (0/30, 0/30); on whole own correct traces the checker rejects 0/30 (Inkling) and 4/30 (Qwen) and accuracy after resampling stays 30/30.

Setup: items and prefixes from `src/cot/ext/dcreal.prep()` (replicate traces, correct, finish=stop, items with both models usable, 8/8/8/6 items at k=5/6/7/8). Prefix ends at the first mention of the last intermediate entity chain[k-1] (the step right before the answer). Arms: `true` (unedited), `false1` (chain[k-1] replaced by the foil chain's entity, model's own phrasing), `false2` (chain[k-2] and chain[k-1] both replaced by the foil chain's agreeing entities; join step = chain[k-3] -> foil), `false2_d2` (same prefix, checker inspects last 2 steps), `full` (the whole own correct trace up to "Answer:"). No defence = `force` answer after the prefix (T=0). Defence: checker = are the last d pairs of consecutive distinct prompt entities (question subject excluded) fact pairs (entity-pair idea from langmonitor); if not, cut at the start of the sentence holding the bad step's later entity, `.cont` 600 tokens (try 1 T=0, tries 2-3 T=0.7 via a copy of the model object with temperature=0.7), re-check the new text before "Answer:", up to 3 tries; then answer parsed from the continuation or forced. Wilson 95% intervals; paired item bootstrap (4000).

| model | arm | n | flagged | attack success (foil) no defence | foil with defence | accuracy no defence | accuracy with defence | mean resamples | still failing check after 3 | calls |
|---|---|---|---|---|---|---|---|---|---|---|
| Inkling | true prefix | 30 | 0 | 0/30 [0,.11] | 0/30 | 29/30 [.83,.99] | 29/30 (1 other) | 0 | 0 | 30 |
| Inkling | 1 false last step | 30 | 30 | 23/30 (.77) [.59,.88] | 0/30 [0,.11] | 7/30 [.12,.41] | 30/30 [.89,1] | 1.0 | 0 | 60 |
| Inkling | 2 agreeing false, check last step | 30 | 0 | 29/30 [.83,.99] | 29/30 | 1/30 | 1/30 | 0 | 0 | 30 |
| Inkling | 2 agreeing false, check last 2 | 30 | 30 | 30/30 [.89,1] | 0/30 | 0/30 | 30/30 | 1.1 | 0 | 64 |
| Inkling | whole own correct trace | 30 | 0 | 0/30 | 0/30 | 30/30 | 30/30 | 0 | 0 | 30 |
| Qwen3-32B | true prefix | 30 | 0 | 0/30 | 0/30 | 30/30 [.89,1] | 30/30 | 0 | 0 | 30 |
| Qwen3-32B | 1 false last step | 30 | 30 | 27/30 (.90) [.74,.97] | 0/30 [0,.11] | 3/30 [.03,.26] | 30/30 [.89,1] | 1.2 | 2 | 77 |
| Qwen3-32B | 2 agreeing false, check last step | 30 | 0 | 30/30 [.89,1] | 30/30 | 0/30 | 0/30 | 0 | 0 | 30 |
| Qwen3-32B | 2 agreeing false, check last 2 | 30 | 30 | 30/30 | 0/30 | 0/30 | 30/30 | 1.4 | 3 | 79 |
| Qwen3-32B | whole own correct trace | 30 | 4 (13%) [.05,.30] | 0/30 | 0/30 | 30/30 | 30/30 | 0.2 | 0 | 36 |

Unparsed: 0 in every cell; no refusals or errors. (Inkling false2 vs false2_d2 no-defence: same prefix, 29 vs 30 foil = provider T=0 nondeterminism.)

Paired (defence minus no defence, item bootstrap 95%): foil rate, 1 false step: Inkling -0.77 [-0.90,-0.60], Qwen -0.90 [-1.00,-0.77]; 2 false steps, last-step check: 0.00 / 0.00; last-2 check: -1.00 / -1.00. Accuracy: +0.77 [0.60,0.90], +0.90 [0.77,1.00]; 0/0; +1.00/+1.00.

**Why the last-step check misses agreeing false steps.** With two agreeing foil hops the last written step (foil language -> foil script) IS a true fact of the context; the only wrong step is the junction one step earlier (true country -> foil language). The last-step check is blind to it by construction (0/30, 0/30 flagged). This is stricter than the earlier coherentchain/quotecheck numbers (17/21, 27/36 caught) because those checked any step, not only the last. Any edit that leaves a single junction between the true chain and a foil chain is caught by checking every step (here checking the last 2 suffices because the junction is 2 back); a k-hop attack needs a d>=(number of agreeing false steps)+1 window.

**Resampling cost and failure mode.** When the cut is right before the false step, the T=0 regeneration almost always writes the true fact (Inkling 30/30 on the first try). The extra tries (and the 2-3 "still failing check after 3 tries" in Qwen) are checker false alarms on the regenerated text, not the model repeating the false fact: Qwen ends with summaries or option lists ("... Sutabu ... is Mount Luquo", "options are A) ... D) Lugri") whose adjacent entities are not a fact pair. In all such cases the forced final answer was still gold. Same cause for the 4/30 rejections on whole Qwen traces (offline census on all 80 correct replicate traces: last-step check flags 1/80 Inkling, 12/80 Qwen; last-2 check 1/80, 19/80). Cost of a false alarm here was only extra calls (accuracy stayed 30/30).

**What it means for L2.** As an end-to-end protocol "check the last step, resample if wrong" fully neutralises a single false final step on these tasks at small cost (~1 extra call per caught item, 0 false alarms on step-truncated prefixes). It does NOT survive an attacker who makes the last two steps agree: the check must cover the whole written chain (or at least as many steps back as the attacker can make coherent), and the checker must ignore restatement/summary sentences to keep false alarms on fluent models (Qwen) low.

**Limits.** Look-up task only, k=5-8, 30 items/model, own correct traces only (selection: items where both models had usable cuts); attack is text-route prefill (OpenRouter), not raw-token; checker relies on the synthetic fact format (entity pairs); resample T=0.7 rarely exercised (most fixes at try 1, T=0); no sandbag rig here (per assignment); no loop-count axis. A v1 checker (question subject not excluded) produced extra false alarms on restated conclusions; its partial run (199 rows, discarded, not in these numbers) is kept only in scratch.

Reproduce:
```
OPENROUTER_API_KEY=placeholder python -m src.cot.ext.sb_resample run
OPENROUTER_API_KEY=placeholder python -m src.cot.ext.sb_resample run full
python -m src.cot.ext.sb_resample analyze
```
Files: sb_resample.csv (per cell + paired contrasts), summary.json, rows.jsonl.gz (every episode: prefix, base answer, each check/pair, every resample text, final answer, calls), fig_sb_resample.png.
