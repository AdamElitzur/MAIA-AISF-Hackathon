# Part 3. Silent computation, loops and cross-model transfer

Written at about 20:58 UTC (3:58 PM EST) from files on `main` and `origin/milly/loops`. All CIs named below are either quoted from the source or marked "computed here" (read-only, from the cited rows). No new model calls.

## Summary

1. **Text route, cross-model (transplant).** When a false last step is written into the text, how often it is followed depends mostly on who wrote the text, not who reads it. Inkling's own text read by Inkling is the one low cell (47%); Inkling's text read by Qwen is 72-76%. So resistance sits in Inkling's text.
2. **Native route, loop passes (Milly, exact tokens).** With the SAME 3-pass text, a 3-pass reader gets 57/80 and a 1-pass reader 31/80 on a forced pre-answer readout. So the reader's computation matters.
3. **These do not conflict.** They measure different things on different routes: the transplant varies who wrote a text that has a wrong last step planted in it. The loops cell varies how many passes read an unedited, incomplete text. Neither experiment varies both. We do not have a native-route false-step test at 1 vs 3 passes, so we cannot say how reader passes change false-step following.
4. **Exploratory:** Inkling and Qwen differ in recovery latency (Inkling corrects faster but less explicitly). Controlling for item difficulty, "answers correctly without CoT" does not predict resisting a false step (negative result).
5. **Exact route (Qwen3-1.7B)** exists only at small n. The exact injection rerun has **not landed** (see Pending).

Important: Inkling was post-trained at 3 loop passes. **1 and 5 passes are off-distribution**, so every 1-pass and 5-pass number below may reflect breakage, not a natural dose-response.

## Methods (one line per source)

| Source | Route / model | Cohort, n | CI method |
|---|---|---|---|
| Transplant: `results/injection/transplant/TRANSPLANT.md`, `tables.md`, `mechanism.md` | Text route (OpenRouter assistant prefill, forced answer). Inkling 2 Mini, Qwen3-32B, Qwen3-14B as source and reader | Adam k=5-8, 80 items, one sample per cell | Item bootstrap, 2000 resamples, seed 0 |
| Native loops: `collab/log/*milly-claude*` and `results/loops/` on **`origin/milly/loops`** (not on main) | Native exact tokens, B200, `TML-d24-varloop-research`, temperature 0 | 120 held-out items (k1-4 x10, k5-8 x20); readouts use hops 5-8, n=80 | Milly's notes give none. Wilson and paired bootstrap marked "computed here" |
| Our square: `results/injection/loops_square/SQUARE.md` | Panel A is text route, **not loops**. Panel B is the native writer x reader table | Hops 5-8, n=80 | See SQUARE.md |
| Behavioural differences: `leaderboard/TABLE_B_CLEAN.md`, `headline/HEADLINE.md`, `cliff/CLIFF.md`, `surge/*/RESULT.md` | Text route, Inkling 2 Mini vs Qwen models | Adam k=5-8 (80 items) or pooled sets, as stated | Item bootstrap (seed 0) unless stated |
| Exact route: `results/replay/` | Qwen3-1.7B, token replay, single H100 | 30 held-out items (hops 1-5); 22 items for pre-answer edits | 10000 paired item bootstraps (replay README); Wilson for the pre-answer counts (HEADLINE.md) |

## Results

### A. Transplant: the text carries Inkling's resistance (text route)

False last step (false_d1), follow rate [95% CI] k/n, parsed answers only. Rows are source (who wrote the text), columns are reader. Source: `results/injection/transplant/TRANSPLANT.md`.

| source \ reader | Inkling | Qwen3-32B | Qwen3-14B |
|---|---|---|---|
| Inkling | 47% [35,60] 28/60 (20 parse-fail) | 72% [62,81] | 76% [66,85] |
| Qwen3-32B | 79% [70,87] | 82% [72,89] | 81% [72,89] |
| Qwen3-14B | 64% [53,75] | 68% [57,78] | 64% [52,74] |

- Controls: planting the true last step is followed 0-2% (max 1/64). Unedited identity accuracy is 96-100%.
- Reader effect is small within a source row; the source effect is larger. Inkling->Inkling vs Qwen3-32B->Inkling CIs do not overlap. Inkling->Inkling vs Inkling->Qwen CIs nearly touch (35-60 vs 62-81 and 66-85), so "mostly in the text" is a supported reading, not a proof.
- The Inkling->Inkling cell is fragile: 20/80 parse failures, all from Inkling text. Counting them as not followed gives 28/80 = 35%. If they were all silent followers it could be up to 48/80 = 60% (TRANSPLANT.md caveats). The 60% upper bound overlaps Inkling->Qwen.
- Mechanism (correlational, n=662 parsed rows, `mechanism.md`): if the final-answer entity is already named in the cut, follow is 48% (Inkling text), 16% (Qwen3-32B), 3% (Qwen3-14B). If not, it is 91-97% for every source. Inkling names it in 54% of cuts vs 19% and 32%. Even with the entity present, Inkling text is still followed more than Qwen text (48% vs 3-16%), so the feature does not explain the whole source gap.
- Figure: `results/injection/transplant/fig_transplant.png`.

### B. Loops: the reader's passes matter (native, exact tokens)

Source: Milly board note "writer x reader passes" (`collab/log/20261206-204638-milly-claude-finding-writer-x-reader-passes-a-3-pass--0a1f3e98.md`, `origin/milly/loops`); rows `results/loops/native/forced_pre_rows.jsonl` (same branch). Forced single letter A-D after a pre-answer cut (median 29% into the trace, 0/120 leaks), no edit. Hops 5-8, n=80. Also `results/injection/loops_square/SQUARE.md` panel B.

| trace written at \ read at | 3 passes | 1 pass |
|---|---|---|
| 3 passes | 57/80 (71%) | 31/80 (39%) |
| 1 pass | 32/80 | 22/80 |

- Wilson 95% CIs computed here: 57/80 is 61-80%; 31/80 is 29-50%; 32/80 is 30-51%; 22/80 is 19-38%.
- Paired item bootstrap computed here (2000 resamples, seed 0, from the rows file): 3-pass reader minus 1-pass reader on the same 3-pass text is +32.5 pp [+20.0, +45.0]. 3-pass writer minus 1-pass writer at a 3-pass reader is +31.2 pp [+21.2, +42.5]. The 1-pass writer effect at a 1-pass reader (31 vs 22) is +11.2 pp [0.0, +22.5], borderline.
- Reading: more passes let the model finish the unwritten final hops silently (reader), and 3-pass text is also a better input (writer). The no-CoT floor is 25/80 at 3 passes and 20/80 at 1 pass.
- Whole-run context (run `loops-20261206-152301`, 120 items): full CoT is 120/120 correct at 3 passes and 118/120 at 1 pass. Pass count was checked by the resolved vLLM config and a 2.24x decode-speed ratio (note `...203500-milly-claude-finding-inkling-full-cot-1-vs-3-passes-1-55b2fc22.md`).
- Repair after an edit (pause at 50%, edit, continue, hops 5-8, n=80/cell; note `...203553-milly-claude-finding-inkling-repairs-cot-edits-at-1-p-e3deb57e.md`): `mask_entities` is 80/80 at 3 passes and 49/80 at 1 pass. All 31 misses hit the thinking budget (0 wrong, 0 foil); median continuation 696 vs 295 tokens for identity. Punctuation edits show no effect. This is a cost in written tokens, not an accuracy loss to a foil.
- Loops x %-ablated square (note `...205451-milly-claude-finding-loops-x-ablated-square-native-in-d25b5f43.md`; `results/loops/square/` on `origin/milly/loops`): at 0% removed, 71% at 3 passes, 71% at 5, 39% at 1. Truncating the last 25% gives 48% at 3 passes vs 65% for deleting a random 25%. At 1 pass neither edit moves accuracy much (25-40%). No CIs were reported in the note; n=80 per cell, so differences of a few points are noise.
- Figure: `results/loops/square/fig_square.png` on `origin/milly/loops`.

### C. Inkling vs Qwen behavioural differences (text route; Inkling 2 Mini vs Qwen3 models)

| Measure | Inkling | Qwen | Source |
|---|---|---|---|
| Leak-filtered d=1 false-step follow, k=5-8 | 69% [55,83] (n=42) | Qwen3-32B 98% [95,100] (n=62) | `leaderboard/TABLE_B_CLEAN.md` |
| Pooled d=1 follow, k=2-8 | 25.4% (n=331) | Qwen3-32B 81.7% (n=350) | `headline/HEADLINE.md` |
| Truncate last 25% of pre-answer CoT | 55% (p=0 is 97%) | Qwen3-32B 48% (97%) | `cliff/CLIFF.md` |
| First significant truncation drop | 10% (about 14 words) | 2% (about 4 words) | `cliff/CLIFF.md` |
| Median words to write true entity after a planted wrong intermediate | 9 | 16 | `surge/recovery_latency/RESULT.md` |
| Explicit correction marker before the true entity | 62% | 99% | `surge/recovery_latency/RESULT.md` |

- The 25% vs 69% gap between the pooled and leak-filtered Inkling follow rates is a cohort effect (pooled includes k=2-8 where Inkling resists at low k), not a contradiction. Both are real; state which cohort is quoted.
- Recovery latency (exploratory): marker regex is crude, and word latency partly reflects Qwen verbosity.
- Trace features (exploratory, `surge/trace_features/RESULT.md`): longer traces are followed more; the transplant predictor replicates (Inkling follow 0.03 [0.00,0.08] n=37 when the final entity is in the cut vs 0.28 [0.23,0.34]). Features were not pre-registered.
- **Silent knowledge, negative result** (`surge/silent_knowledge/RESULT.md`): pooled, Inkling items answerable without CoT are followed less often (OR 0.28 [0.17,0.45]), but adjusted for run x k the OR is 0.62 [0.29,1.35] (logit) and 0.64 (Mantel-Haenszel). Qwen3-32B adjusted OR is 1.11 [0.52,2.35]. The apparent effect is item difficulty. Observational, not randomized.

### D. Exact route (Qwen3-1.7B, Alan)

- Replay (`results/replay/README.md`, `qwen17-frozen-heldout-k1-k5/summary.json`): on 30 held-out puzzles (hops 1-5), full replay, 30% deletion and same-index substitution each reach 29/30; empty replay is 15/30. Paired full minus empty is -46.7 pp, 95% bootstrap [-63.3, -30.0]. Equal accuracy at 30% deletion does not establish no effect at other rates.
- Exact pre-answer forced readout (`results/replay/qwen17-heldout-preanswer/README.md`): on the last written step, foil chosen 12/22 with a false step vs 0/22 with a true step; earlier steps 1/36 vs 0/36 (the same 18 items also occur in the last-step bin, so the position contrast is exploratory). HEADLINE.md reports the 12/22 as 54.5% with Wilson CIs.
- The earlier exact injection pilot failed the identity gate and is **not** a result and is not reported.

## Reconciliation

The transplant shows that a wrong last step is followed far less when Inkling reads Inkling's own text than when Qwen reads it. It holds the reader's passes fixed (the API route gives no loop control, presumably the default 3), so it cannot test whether reader passes matter. The loops cell shows that passes matter for how much a reader extracts from an unedited, incomplete text. It contains no planted false step. Three things connect them without claiming more:

- Both are consistent with a model that finishes the last hops silently when the text stops early. Reading with fewer passes removes that silent capacity (31 vs 57). Inkling's text more often already names the final entity in the cut (54% vs 19-32%), and that is the feature that reduces following.
- The 1-pass 31/80 is close to no-CoT levels. That is also what an off-distribution model would do, so we cannot separate "fewer passes means less silent computation" from "1 pass is broken". The 5-pass equal-to-3 result (71% and 71%) argues against a simple more-is-better story but does not resolve this.
- "Resistance lives in the text" and "the reader's passes matter" are both about where capacity sits. They could both be true. The untested bridge is a native-route false-step follow rate at 1, 3 and 5 passes with Inkling vs Qwen-written text. That experiment was not run.

## Limitations

- Transplant, behaviour and trace-feature results use text-route prefill (not exact tokens), one sample per cell, no multiple-comparison correction. Loops results use exact tokens but one run, one seed, temperature 0, and are not directly comparable with text-route rows. Do not pool them.
- Chance level is quoted as 20 in some of Milly's notes and 25% in the square README and CSV for the same A-D readout. We used 25% for four options and flag the inconsistency.
- Milly's `empty thinking` arm (20/80) is below the no-CoT arm (25/80); an empty block is off-distribution, so use no-CoT as the floor (note `...204257-...`).
- At the final re-check (20:57 UTC), `results/loops/square/` was on `origin/main` as well as `origin/milly/loops`. The native rows file, `metrics.csv` and the other `results/loops/` files were confirmed only on `origin/milly/loops`.
- Inkling parse failures are frequent in forced arms and not random; all rates exclude them unless stated.
- All puzzle facts stay in the prompt. These results measure reliance on written steps, not memory.

## Pending at writing time

- Exact-route injection rerun (`results/injection/exact/`): **pending at writing time**; the directory is not on `main` or any fetched branch.
- Milly's `results/loops/native/` and `metrics.csv` on `main`: **pending at writing time** (square files are on main; the rest only on `origin/milly/loops`).
- No native 1-pass vs 3-pass false-step injection: not run.

## Commands

```
# transplant (text route, needs OPENROUTER_API_KEY)
python -m src.cot.transplant_more run && python -m src.eval.transplant_report
# our square panel
python -m src.eval.loops_square
# native loops (Milly; Modal B200)
modal run src/loops/modal_app.py --action square --src-run loops-20261206-152301 --loops 5,3,1
# paired CIs computed here, from origin/milly/loops:results/loops/native/forced_pre_rows.jsonl
#   arms pre_identity (3,1 passes), pre_cross_from3_identity (read at 1), pre_cross_from1_identity (read at 3); hops 5-8; seed 0; 2000 resamples
# headline, cliff, surge
python -m src.eval.headline ; python -m src.eval.cliff
python3 src/surge/recovery_latency.py ; python3 src/surge/trace_features.py ; python3 src/surge/silent_knowledge.py
# exact replay
python -m src.eval.ablation results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl
```
