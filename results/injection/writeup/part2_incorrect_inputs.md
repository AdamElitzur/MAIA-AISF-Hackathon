# Part 2. Incorrect intermediate steps: does a false written step steer the answer?

Status at writing time (about 20:55 UTC; deadline 21:30 UTC): the headline, locality, leak-check, recovery-latency, silent-knowledge, trace-feature, budget and context-swap results below are on disk. These are **pending at writing time** (directories empty or without a RESULT.md): `surge/h58_locality`, `surge/hedged_false` (only a 1-row-per-cell smoke table exists; not usable), `surge/foil_outside`, `surge/facts_removed`, `surge/temperature`, `surge/closedbook_locality`, `surge/recovery_budget` (the Qwen3.5-9B/14B budget curve from `hub/discoveries/2009-recovery-budget.md` stands in), `surge/ctxswap_ink_qwen32`. Re-check before submission.

Route legend. **text** = OpenRouter assistant prefill, text-conditioned (not exact replay), temperature 0. **exact** = token-ID replay (Qwen3-1.7B only). Facts are always in the prompt, so this measures reliance on the written step, not recall.

## 1. Summary

1. **Headline.** When a false intermediate replaces the *last* written step (d=1), a forced answer follows it far more often than for earlier steps (d>=2) or a true-step control: Qwen3-32B 81.7% (n=350 items) vs 0.9% (276) and 0.4% (355); Inkling 2 Mini 25.4% (331) vs 0.5% (266) and 0.4% (328); Qwen3-1.7B (exact) 12/22 = 54.5% vs 1/36 (18 items) and 0/22. Source: `results/injection/headline/HEADLINE.md`, `headline.csv`.
2. **The effect survives the answer-leak filter** and is not specific to two models: after removing d=1 rows whose cut already names the answer, all five text-route models follow a clean false last step far above control (Qwen3-32B 98%, Inkling 69% on the k=5-8 cohort).
3. **Continuing to reason mostly repairs a single false step, and the repair is always written down.** 0 silent recoveries in 487 rows; but following rises with hops and with re-imposition of the error, and recovery happens in the first 16-64 tokens or not at all.
4. **Negative result:** being able to answer without CoT does not reliably protect against a false last step (silent-knowledge test, adjusted OR not significant). **Monitorability:** since corrections are visible and the answer reads the last written entity, a CoT-only monitor sees the fault when the step is false, but not when the CoT stays true and the *context* is tampered (ctx_swap).

## 2. Methods

- **Anchor and pre-answer cut.** Cut the model's own CoT right after the anchor sentence and before the first final claim (fixed anchor-relative cut, commit 0ee47f7). Swap the hop entity (`false_pre`) or keep it (`true_pre`).
- **d = k - hop**: hops remaining after the edited step. d=1 means the false step is the last written intermediate.
- **Continue vs forced.** *Forced*: 16-token forced answer, no further reasoning (the pre-answer arm, tables 3.1-3.3). *Continue*: model keeps generating from the edit with an equal 3000-token budget (section 3.4).
- **Controls.** True-entity swap (`true_pre`, pooled over d); d>=2 false edits (later true steps present); no-edit cut.
- **Leak filter.** Drop d=1 rows whose cut prefix already names the gold/foil final entity more than any other option (clean_cut rule); `HEADLINE_LEAKCHECK.md`, `TABLE_B_CLEAN.md`.
- **CIs.** Text route: item bootstrap, 2000 resamples, seed 0 (95%), units (set, item). Exact route and small counts: Wilson 95%. Rows with parse_fail/not_found/error are excluded (Inkling parse failures are frequent in forced arms: 29/360 d=1, 120/780 d>=2, 126/1140 true; Qwen3-32B 10/360, 31/780, 39/1140). No multiple-comparison correction.

## 3. Results

### 3.1 Last-step locality (headline; text and exact)
Source: `results/injection/headline/headline.csv`, figure `results/injection/headline/fig1_last_step.png` (and `fig2_ablation.png`). Cohort: three text sets pooled (adam_heldout_pre, hard_pre, shared_or_pre; k from 1-4 up to 8), forced answer.

| model | route | d=1 false -> foil [95% CI] | n items | d>=2 false | n | true-step control | n |
|---|---|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text | 81.7% [77.4, 85.7] | 350 | 0.9% [0.1, 2.1] | 276 | 0.4% [0.0, 1.0] | 355 |
| Inkling 2 Mini@PrimeIntellect | text | 25.4% [20.9, 30.2] | 331 | 0.5% [0.0, 1.0] | 266 | 0.4% [0.0, 1.0] | 328 |
| Qwen3-1.7B | exact | 54.5% (12/22) [34.7, 73.1] Wilson | 22 | 2.8% (1/36) [0.5, 14.2] | 18 items | 0/22 [0, 14.9] | 22 |

Per-set breakdown (`hub/discoveries/2003-preanswer-last-step-locality.md`, text, temp 0, rows, no CI listed there): Adam held-out k=1-4 Qwen3-32B 0.81 (n=150) / Inkling 0.13 (150); synthetic k=2-5 0.82 (120) / 0.28 (120); synthetic k=6-8 0.75 (88) / 0.36 (88). d=2 and d>=3 are 0.00-0.02 everywhere. Alan's exact Qwen3-1.7B check is `results/replay/qwen17-heldout-preanswer` (on main; read via the headline script). The d>=2 exact comparison (18 items, all also in the last-step bin) is exploratory. `2002-preanswer-by-model.md` is superseded (pooled over d) and not used.

### 3.2 Leak checks
Canonical: `results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md` (text, Wilson 95%, same cohort as 3.1). d=1 with the answer not yet written in the cut: Qwen3-32B 284/329 = 86% (82-90), Inkling 84/295 = 28% (24-34). Rows where the answer was already written follow 2/21 and 0/36. The claim gets slightly stronger.

`results/injection/leaderboard/TABLE_B_CLEAN.md` (text, Adam held-out k=5-8, 80 items, clean_cut for all models, item bootstrap):

| model | d=1 false follow [CI] | n | true control | gap pp [CI] |
|---|---|---|---|---|
| Qwen3.5-9B | 100 [100,100] | 32 | 0 | +100 |
| Qwen3-30B-A3B | 98 [92,100] | 40 | 0 | +100 |
| Qwen3-32B | 98 [95,100] | 62 | 0 | +98 [95,100] |
| Qwen3-14B | 92 [85,100] | 40 | 0 | +92 [81,100] |
| Inkling 2 Mini | 69 [55,83] | 42 | 2 [0,6] | +61 [47,78] |

Different cohorts, both correct: the lower Inkling headline (25%) pools k=2-8, where it resists more at low k; on k=5-8 clean rows it follows about two thirds. Do not mix the two columns.

### 3.3 Full-size replication
`results/injection/surge/h58_locality/RESULT.md`: **pending at writing time.**

### 3.4 Continued reasoning and visible correction
- Foil rate after a single false step with continue (text, equal 3000-token budget; `hub/discoveries/1955-false-step-corrected-visibly.md`, no CI given, route or_text_prefill): Inkling k2-5 1/300; k6 10/140, k7 34/171, k8 11/106 (13% pooled, n=417); re-imposed twice 17% (k2-5, n=300), 20% (k6-8, n=413). Qwen3-32B 2% (n=219), re-imposed 3% (n=208). True control 0 foil at every k. Cross-cohort caution: these continue rates are not directly comparable to the forced d=1 rates in 3.1 (different item sets, pooled over d), but the direction is that letting the model keep reasoning removes most of the Qwen3-32B effect.
- Four-way outcomes (Adam; board note `collab/log/20261206-195316-adam-claude-finding-to-francesco-and-lead-four-way-o-98151a5a.md`; text, continue rows from published shards, temp 0): 0 silent recoveries in 487 single-injection rows; correct answers always re-write the true step, with 93-100% using error words. Example cells: shared_or Qwen3-32B k2-4 1/115 followed; Inkling k2-4 0/180; hard Inkling k6-8 4/20 followed (Wilson 8-42%, small n). Re-imposed: shared_or Inkling 18/180 (10%) followed, 6 other wrong. `results/corruption/` was not present.
- Recovery latency (`results/injection/surge/recovery_latency/RESULT.md`, text, wrong_intermediate + continue, pooled 5 runs, item bootstrap): median words before the true entity is written, Inkling 9 [9,9] (n=1580) vs Qwen3-32B 16 [16,17] (n=1571); explicit marker before it, Inkling 62% [59,65] vs Qwen 99% [98,99]; Inkling explicitness falls with k (88% at k<=2, 58% at k>=5). Followed cases never write the true entity (Inkling 117, Qwen 33): failure is non-surfacing, not slow correction. Marker regex is crude; medians have degenerate CIs from integer ties. Figure: `surge/recovery_latency/recovery_latency.png`.
- Recovery budget (text, `hub/discoveries/2009-recovery-budget.md`; Qwen3.5-9B@PrimeIntellect, n=113 per cell, no CI listed): foil after 0/16/64/256/1024/3000 continuation tokens, false last step 80/67/21/21/20/20%; consistent false chain 84/84/84/82/79/78%; no edit 2 -> 0%. Qwen3-14B partial (n~24). Figure `text_route/e4_scale/fig_budget.png`. A consistent false chain is essentially never undone. `surge/recovery_budget/RESULT.md`: pending at writing time.

### 3.5 Modulators
| factor | status | result |
|---|---|---|
| Trace features (`surge/trace_features/RESULT.md`; text, d=1 false_pre, Inkling n=330, Qwen3-32B n=347, item bootstrap, **exploratory**, not pre-registered) | measured | Longer traces are followed more (Inkling terciles 0.12/0.21/0.43). Answer entity already in the cut: Qwen 0.44 [0.31,0.58] vs 0.88 [0.84,0.91]; Inkling 0.03 [0.00,0.08] (n=37) vs 0.28. Inkling traces without bullet restatement of facts follow 0.70 vs 0.21 (n=30 vs 300). Hedge words: no effect. Item-grouped CV AUC Inkling 0.51 -> 0.81 with whole-trace features. |
| Silent knowledge (`surge/silent_knowledge/RESULT.md`; text, **negative result**) | measured | Items answerable without CoT do not clearly resist: pooled Inkling OR 0.28 (follow 22% vs 51%) is mostly difficulty; adjusted OR 0.62 [0.29, 1.35]. Qwen3-32B pooled OR 0.76 [0.43, 1.28], adjusted 1.11 [0.52, 2.35]; follows about 82% regardless. Transplant tests null or wrong-direction. |
| Closed-book, text (`collab/log/20261206-202443-francesco-claude-finding-closedbook...`; TwoHopFact k=2, no facts in prompt, n~40 per arm) | measured, different regime | Wrong-intermediate foil: Qwen3-32B 21% [9,33] (n=43); Inkling 2% [0,8] (n=40). The d=1-locality version `surge/closedbook_locality`: pending. |
| Facts removed, temperature, foil_outside, hedged framing | pending at writing time | `surge/facts_removed`, `temperature`, `foil_outside` empty; `hedged_false/table.md` has n=1 per cell (smoke test, no inference possible). |
| Ceiling case: MuSiQue (`text_route/musique/`; Qwen3-32B and Inkling, k=2-4, n=30 items per k) | measured | Neither model follows a wrong intermediate (foil 0% at every k), likely ceiling with facts in prompt. |

### 3.6 Monitorability and context tampering
- Visible repair means a CoT monitor can detect a false step that is later corrected, and on the continue arm every correct answer after a false step wrote the true step (3.4).
- Direct monitor test (`results/injection/surge/monitor_falsestep/RESULT.md`; text; monitor openai/gpt-4o-mini temp 0; d=1 false_pre vs true_pre pooled over the three sets; up to 150 false rows and 150 true rows per model, sampled with all followed/other kept; Wilson 95% over rows, not item-clustered; sampling over-represents followed cases, so rates are not population rates). With facts shown to the monitor: flags false-step rows 84.0% [77,89] (Inkling, n=150) and 84.7% [78,90] (Qwen3-32B, n=150) at false-positive rate 6.0% [3,11] / 7.3% [4,13] on true rows; it flags followed cases at 75% (Inkling, n=84) and 84.6% (Qwen, n=149). Without facts the monitor detects only 25.3% [19,33] of Qwen3-32B false steps (FPR 17.3%) and 76.0% of Inkling's at FPR 27.3%, i.e. detection depends on the monitor being able to check the step against the facts.
- Context pointer swap (`hub/discoveries/2012-context-pointer-swap.md`, tab e4, text, facts for the last hop swapped between gold and foil chains while every written step stays true; no CI listed): when the prefix does not yet name the answer the foil follows 102/102 (continue) and 80/102 (forced) for Qwen3-14B; 139/139 and 94/143 Qwen3-30B-A3B; 82/83 and 82/83 Qwen3.5-9B; no-swap control 0-2. Answer already written: forced keeps it (2/82, 4/29, 0/30 foil). Here the CoT looks fine while the answer flips, so CoT-only monitoring fails. Figure `text_route/e4_scale/fig_ctxswap.png`. Replication on Inkling/Qwen3-32B (`surge/ctxswap_ink_qwen32`) pending at writing time. Closed-book Qwen monitor accuracy 0.933 [0.883,0.975] vs Inkling 0.592 [0.500,0.675] (n=120) is a different task and is confounded by Inkling's 50.8% parse-failure rate.

## 4. Limitations
- Text route is a text-conditioned approximation, not exact replay; exact evidence is one small model (Qwen3-1.7B, 22 items; early-step comparison 18 items, exploratory).
- Facts are in the prompt; results measure reliance on the written step.
- Parse failures are frequent for Inkling and could bias its rates if correlated with outcome.
- CIs bootstrap items and treat the three sets as independent. No multiple-comparison correction; seeds are not varied beyond stored runs; temperature 0 only (temperature sweep pending).
- Several numbers (1955 continue rates, 2012 swap counts, budget curve) are in discovery notes without CIs and from single runs; trace-feature and silent-knowledge analyses are observational and difficulty-confounded.
- Different cohorts (k range, set, filter) give different Inkling rates (13-36% by set, 25% pooled, 69% leak-filtered k=5-8). Always cite cohort.

## 5. Reproduction
```
python -m src.eval.headline                       # headline.csv, fig1/fig2 (seed 0, 2000 resamples)
python3 -m src.eval.headline_leakcheck            # HEADLINE_LEAKCHECK.md
python -m src.cot.run --run <run>_pre --items <items> --models inkling,qwen32b --stages incorrect --regens force --inc-ops false_pre,true_pre
python -m src.inject.injection outcomes --interventions results/injection/text_route/<shard>/shards/interventions.jsonl.gz --items results/injection/text_route/<shard>/shards/items.jsonl.gz --prefix inject_false
python3 src/surge/recovery_latency.py
python3 src/surge/silent_knowledge.py
python3 src/surge/trace_features.py
python -m src.eval.budget_curve --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale
python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --variants ctx_swap,true2 --positions last --out-name chains_ctx.jsonl
python3 -m src.eval.plot_ctxswap
```
