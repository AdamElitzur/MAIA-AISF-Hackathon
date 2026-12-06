# Part 1. Necessity and ablation: when does a model need its written reasoning, and which parts?

Route key. **text** = OpenRouter assistant prefill, text-conditioned, forced answer, temperature 0, seed 0 (not exact replay). **exact** = token-ID replay. Models: Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra unless stated. CIs are item-bootstrap 95% unless stated. All paths are relative to the repo root. Everything here is a small-n, single-seed, two-to-four-model study of a synthetic in-context multi-hop puzzle (4-way multiple choice, chance 25%). Treat it as exploratory.

## 1. Summary

1. **Written reasoning becomes necessary around 4-5 hops.** Without it, accuracy is at ceiling for k<=3 and falls toward chance by k=6-8, while full CoT is 100% at every k (text route; Qwen3-32B immediate 80% at k=4, 33% at k=5; Inkling 77% at k=5, about 20% at k=8; n=30 items per cell).
2. **A clean pre-answer cut shows that the END of the reasoning carries the answer.** Cutting the last 25% of the pre-answer CoT drops accuracy from 97% to 55% (Inkling) and 48% (Qwen3-32B), within ~12-16 pp of the no-CoT floor. Deleting 50% of the words at random leaves 95% and 94%. A contiguous 25% block anywhere earlier is harmless, so position, not amount, matters (text, k=5-8, n=79-80).
3. **Formatting carries nothing; the entity chain does.** Punctuation, case, whitespace and stopword edits leave accuracy at 94-97%. Keeping only the entity names gives 97% (Qwen3-32B) and 100% (Inkling) (text, n=79-80).
4. **The standard full-trace ablation hides much of the reliance.** If the stated answer survives the edit, the model can copy it. Under the same edit, pre-answer cuts change the forced answer 2-3x as often as full-trace cuts at 100% removal and 4-13x at 50% removal.

## 2. Methods specific to this section

- **Pre-answer cut.** `src.cot.edits.cut_before_answer` truncates each model-written trace before its first final claim, so no answer text can be copied. All "clean" ablations apply an op to that cut and then force an answer. Rows where the model does not emit a parseable letter (null pred) are excluded from numerator and denominator (counts in the source tables) unless stated. Inkling often runs on after the letter, so its excluded counts are larger.
- **Ops.** `pre_truncate` p (remove the last fraction p of words), `pre_delete` p (random word deletion), `pre_dash` (random words replaced by a dash, length kept), `pre_reverse` (sentence order), and `src.loops.perturb.apply` perturbations. `p=1.0` truncate is the empty CoT.
- **Cohorts.** *Adam k=5-8*: frozen held-out, the 80 items in `.runs/lb_items.jsonl` (20 per k). Qwen3-32B has 79 usable traces. *Shared_or / hard*: synthetic hop puzzles, k=1-5 and k=6-8, n=30 per k, used for necessity onset. *Effort sweep*: first 20 items per k. The legacy "full-trace" ablations are kept only for the confound comparison in 3.5.

## 3. Results

### 3.1 Necessity onset (immediate vs full CoT)

Sources: `results/injection/hub/discoveries/1955-cot-necessity-onset.md`; `results/injection/surge/story_figure/RESULT.md` panel A; `results/injection/effort_sweep/SUMMARY.md`; `results/injection/leaderboard/LEADERBOARD.md` Table A. Figures: `results/injection/surge/story_figure/story.png`, `results/injection/effort_sweep/fig_effort.png`, `results/injection/leaderboard/fig_leaderboard.png`.

Immediate-answer accuracy (correct/n), text route, shared_or k=1-5 + hard k=6-8, n=30 per cell (discovery 1955; full CoT is 30/30 at every k for both models):

| k | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|
| Inkling 2 Mini | 30/30 | 28/30 | 23/30 (77%) | 14/30 | 6/30 | 6/30 |
| Qwen3-32B | 29/30 | 24/30 | 10/30 (33%) | 12/30 | 8/30 | 7/30 |

Pooled over the leaderboard cohort (Adam k=5-8, n=80 items, one greedy run; `LEADERBOARD.md` Table A): immediate 44% [32,55] (Inkling), 32% [22,42] (Qwen3-32B), 31% [21,41] (Qwen3-14B@DeepInfra), 25% [16,35] (Qwen3.5-9B@PrimeIntellect), 19% [10,28] (Qwen3-30B-A3B@DeepInfra); full CoT 100% for all. Necessity gaps +56 to +81 pp; neighbouring rows are not reliably different. Reasoning-effort levels (minimal to high, Inkling and Qwen3-32B, n=20 per cell) all restore 1.00 at every k, so accuracy cannot rank effort levels; words written grow with k (Inkling default 86 to 322 words, Qwen3-32B 107 to 398).

**Discrepancy: Inkling immediate accuracy at k=5.** Three cohorts disagree: 23/30 = 77% (shared_or/hard, canonical for the necessity story, panel A and discovery 1955); 15/20 = 75% (effort sweep, first 20 items per k, `effort_sweep/SUMMARY.md`); 20/20 = 100% (Adam k=5 slice, `leaderboard/leaderboard_by_k.csv`). The k=5 Adam slice is 20 items, so its CI is wide, and Adam's k=1-4 items are also at 50/50. The 77% vs 100% gap is item-set difficulty, not noise we can resolve. We treat the 30-item cohort as canonical for the onset curve because it covers all of k=1-8 with one item generator, and we do not pool the three. The effort sweep's own note comparing "0.41 vs 0.77" mixes pooled k=5-8 with k=5 alone and should be read that way. Qwen3-32B is consistent across cohorts (k=5 33%, 40%, 45%). Inkling stays accurate at more silent hops than Qwen3-32B (looped architecture, per 1955), a descriptive observation only.

### 3.2 Clean pre-answer truncation and the cliff

Sources: `results/injection/hub/discoveries/2011-preanswer-ablation-end-carries-answer.md`; `results/injection/cliff/CLIFF.md` and `cliff_table.csv` (canonical for exact values and paired CIs; paired item-bootstrap, 4000 draws, seed 0); `results/injection/surge/cliff_qwen14b/RESULT.md` (2000 draws); `results/injection/headline/HEADLINE.md` Figure 2. Figures: `cliff/fig_cliff.png`, `headline/fig2_ablation.png`, `surge/cliff_qwen14b/cliff.png`. Text route, Adam k=5-8, n=80 (Inkling), 79 (Qwen3-32B), 80 (Qwen3-14B@DeepInfra).

Forced-answer accuracy after `pre_truncate` p (CLIFF.md; null preds excluded):

| p removed from end | 0 | 0.02 | 0.05 | 0.1 | 0.15 | 0.2 | 0.25 | 0.5 | 0.75 | 1.0 (empty) | no-CoT floor |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Inkling | 97 | 96 | 97 | 84 | 77 | 66 | 55 | 51 | 47 | 44 | 44 [34,55] |
| Qwen3-32B | 97 | 86 | 78 | 67 | 61 | 47 | 48 | 28 | 30 | 32 | 32 [22,42] |
| Qwen3-14B (cliff_qwen14b) | 96 | 96 | 90 | 80 | 66 | 61 | 52 | 25 | 22 | 22 | 30 [20,40] |

Random deletion (`pre_delete`) of 25/50/75/100%: Inkling 94/95/79/46, Qwen3-32B 97/94/77/30 (CLIFF.md). Inkling plateaus (no drop until about 5% removed, about 7 words, then monotone to the floor); Qwen3-32B loses 12 pp [5,19] already at 2% (about 4 words); Qwen3-14B is Inkling-like at onset but has no plateau. The 14B-vs-32B contrast at p=0.02 (96 vs 86) is suggestive only (CIs roughly +-10). Dropping only the final derived step costs Qwen3-14B 96% to 81% while deleting the same number of random words costs nothing (96%).

Note: HEADLINE.md Fig 2 and discovery 2011 report the same runs; the "p=0" level is 97% in both CLIFF and 2011 (n=71 and n=77 valid after null-pred exclusion), but 85% (Inkling) and 95% (Qwen) in `block_position` where parse failures count wrong over all 80/79 items. Compare accuracies only within a source. Qwen3-30B-A3B cliff: **pending at writing time** (`results/injection/surge/cliff_qwen30b/` has only `rows.jsonl.gz` and `traces.jsonl.gz`, no RESULT.md yet).

### 3.3 Where: block position, order, content

Source: `results/injection/surge/block_position/RESULT.md` (text, n=80 Inkling, n=79 Qwen3-32B, single run per cell). Accuracy after deleting one contiguous block of the pre-answer CoT:

| deleted block | Inkling | Qwen3-32B |
|---|---|---|
| none | 0.850 | 0.949 |
| 25% at start / early-mid / late-mid | 0.850 / 0.887 / 0.963 | 0.975 / 0.975 / 0.949 |
| 25% at end | 0.500 [0.39,0.61] | 0.481 [0.37,0.58] |
| 10% at start / middle / end | 0.850 / 0.963 / 0.775 | 0.962 / 0.962 / 0.671 |
| 25% scattered | 0.950 | 0.962 |

The effect is graded by recency (10% at the end already hurts Qwen3-32B by about 28 pp). Deleting the end also changes the text next to the forced-answer prompt, a local-context confound that this block experiment does not separate.

Order within the cut (`results/injection/surge/local_order/RESULT.md`, text, n=80 / 79, parse failures count wrong, paired item bootstrap vs the `cut_rejoined` control, accuracy 0.900 Inkling / 0.975 Qwen3-32B): Qwen3-32B shuffle last third -13.9 pp [-21.5,-7.6], shuffle first third 0.0, swap last two -1.3 [-3.8,0.0], swap first two 0.0, full reverse -21.5 [-30.4,-12.7]. Inkling shows no detectable order effect (all deltas within +-5 pp, CIs include 0; reverse 0.900). So for Qwen3-32B order sensitivity sits in the late third, not in one adjacent swap. Formatting alone (raw newlines vs space-joined) moves accuracy by 5-7.5 pp, comparable to the small arms. Note the reverse_sents numbers in `perturb_text/readout_pre` (73% / 90%) use a different control (untouched 97%) and parse handling, so differ from these deltas.

What survives, from `results/injection/perturb_text/readout_pre/SUMMARY.md` and discovery `2038-punctuation-no-effect.md` (text, 80/79 items, parse fails listed in the source): untouched 97% both; no_punct / punct_to_space / punct_period / one_line / lowercase / no_stopwords 96-97% (Qwen3-32B) and 94-96% (Inkling); entities_only 97% / 100%; shuffle_words 94% / 95%; shuffle_sents 92% / 96%; reverse_sents 73% (Qwen3-32B) vs 90% (Inkling); empty 34% / 44%. mask_entities is unscorable (61/80 and 77/79 parse failures; do not read the 63% and 0/2). Paraphrase test (`surge/paraphrase/`): **pending at writing time**. The native exact-route Inkling loop result (mask_entities 80/80 at 3 passes vs 49/80 at 1 pass) is in the Milly/loops lane (`results/loops/`) and belongs to another section.

### 3.4 Lanham-style answer change and the full-trace confound

Source: `results/injection/surge/answer_change/RESULT.md` (text; pre = 80/79 items, one trace each; full = pooled shared_or+hard+adam_heldout, about 340-440 trace-runs per cell, repeats across runs treated as separate units; item bootstrap 2000, seed 0). Fraction of items whose forced answer changes vs the same trace's unedited forced answer:

| model, op | pre-answer cut | full trace | gap |
|---|---|---|---|
| Inkling, truncate 0.5 | 0.394 [0.28,0.51] | 0.034 [0.02,0.05] | +0.36 |
| Qwen3-32B, truncate 0.5 | 0.684 [0.58,0.78] | 0.103 [0.08,0.14] | +0.58 |
| Inkling, truncate 1.0 | 0.493 [0.38,0.61] | 0.187 [0.15,0.22] | +0.31 |
| Qwen3-32B, truncate 1.0 | 0.662 [0.55,0.75] | 0.227 [0.19,0.27] | +0.44 |
| Qwen3-32B, delete 0.5 | 0.039 | 0.000 | +0.04 |

Random delete/dash up to 50% changes <=4% in both settings; reliance appears at >=75% removal. Caveats from the source: the two arms use different item mixes (pre runs are hop-5 lookup, full pools mixed k), so difficulty is not matched; no noise floor is subtracted (param-0 re-queries agree 100%); parse failures are excluded in the primary rate (sensitivity column `chg_pf`). Early-answering curve: pre-answer accuracy rises 0.44 / 0.32 (0% kept, Inkling / Qwen) to 0.86 / 0.95 (100% kept), steepest in the last 20%.

### 3.5 Cross-task and exact route

- **Staged cross-task design** (`results/injection/staged/STAGED.md`, Stage 2; text; Inkling n=75 / Qwen n=79 lookup, n=119/120 computed-state, n=47/109 closed-book after exclusions; pilot-scale). *Lookup:* tail50 minus rand50 = -35 pp [-48,-20] (Inkling), -63 pp [-73,-53] (Qwen3-32B); droplast minus same-count random outside the dropped sentence = -39 [-51,-28] and -16 [-25,-8]. So location beats dose in lookup. *Computed-state arithmetic:* null for tail50 vs rand50 (Inkling 0 [-8,+9], Qwen -2 [-13,+8]); clean accuracy 10% / 32% is near the empty arm (30% / 38%), so this family is near floor and supports no location claim. *Closed-book TwoHopFact:* empty is as accurate as clean (81 vs 79; 70 vs 75), so unscoreable for this contrast. Inkling parse failures are large (clean unparsed 16/75 lookup, 65/119 arithmetic); the lenient-parse sensitivity moves the arithmetic droplast result, so it is parse-sensitive. Different item sets from the Adam cohort, hence lookup clean accuracy differs from CLIFF (Inkling 76% staged vs 97% CLIFF, since unparsed counts wrong).
- **Exact route, Qwen3-1.7B (Arjun)**, `results/ablation/README.md`, `results/ablation/qwen17-frozen-heldout-k1-k5/paired.csv`: 30 held-out puzzles (6 per hop, k=1-5), token-ID replay. Full 29/30, 30% deletion 29/30, 30% underscore 29/30, empty 15/30; empty minus full = -46.7 pp (95% item bootstrap [-63.3, -30.0], 10000 draws, seed 9126). Empty by hop 6/6, 3/6, 2/6, 3/6, 1/6. This is the only exact-route necessity ablation; it uses the full replayed trace including any stated answer, and is on a different cohort from the text-route tables, so do not pool them. Heavier cross-task ablation (Qwen3-32B text, 9 MuSiQue and 15 TwoHopFact items): `results/ablation/cross-task-robustness/README.md`, too small for claims.

## 4. What this does NOT show

- Not exact-route for the 80-item Adam cohort: all clean-cut results are text-conditioned prefill, which re-tokenizes and may differ from the model's own hidden thinking channel. Only Qwen3-1.7B is exact, and it was not run with the pre-answer cut or the cliff.
- Not causal mechanism: we show which text the answer depends on, not that the model "uses it faithfully"; the entity-chain result shows format is irrelevant here, not that the reasoning is human-readable in general.
- One synthetic task family (in-context hop puzzles, 4-way MC), two to four models, one seed, n=79-80 items per point with CI half-widths of about +-10 pp. The p grid above 0.25 is coarse. Parse-failure exclusion is not random, especially for Inkling.
- Leaderboard cross-model rows are not cleanly comparable: the Qwen3-14B/30B/3.5-9B rows are leak-filtered and lack clean pre_ ablations; their legacy full-trace ablations (65/89/60% at truncate 0.5, `LEADERBOARD.md` Table C) are confounded by the copyable stated answer and are not evidence for the clean-cut claims.
- Inkling's necessity onset is cohort-sensitive (see the k=5 discrepancy). The Qwen3-30B cliff write-up and the paraphrase control were pending at writing time.

## 5. Reproduction

```bash
python -m src.eval.cliff                       # cliff/CLIFF.md, cliff_table.csv
python -m src.eval.headline                    # headline/fig2_ablation.png
python -m src.cot.run --run abl_pre_<m> --items .runs/lb_items.jsonl --models <model@Provider> \
  --limit-per-k 0 --stages ablate --ablate-ops pre_truncate,pre_delete,pre_dash,pre_reverse --fracs 0,0.25,0.5,0.75,1.0
python -m src.cot.perturb_pre --runs .runs/lb_inkling2mini .runs/lb_qwen3_32b
python -m src.cot.effort_sweep run --settings immediate,off,default,minimal,low,medium,high && python -m src.cot.effort_sweep report
python -m src.surge.local_order run && python -m src.surge.local_order analyze
python -m src.surge.block_position             # add `rep` to re-report only
python -m src.surge.cliff_qwen14b
python -m src.surge.answer_change
python -m src.cot.staged run --stage 1 && python -m src.cot.staged run --stage 2 && python -m src.eval.staged_report
python -m src.surge.story_figure
python -m src.eval.ablation results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl --csv results/ablation/qwen17-frozen-heldout-k1-k5/paired.csv --figure results/ablation/qwen17-frozen-heldout-k1-k5/paired.png --draws 10000 --seed 9126
```

Raw rows live in gitignored `.runs/` (needs `OPENROUTER_API_KEY`); scored tables are in the paths cited above.
