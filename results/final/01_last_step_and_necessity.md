# 1. The forced answer reads off the last written step, and the written chain is necessary

Section of the final write-up. Scope: (A) last-step locality and (B) necessity and ablation. Every number below was checked against committed files at commit `f88a98a` (2026-12-06). Section 3 below the findings lists each check, and Section 4 lists what is still open.

**Conventions.**
- **Routes are never pooled.** *text* = OpenRouter assistant prefill (`or_text_prefill`): the edited reasoning is supplied as text, so this is not exact token replay. *exact* = native token replay (Qwen3-1.7B on Modal at revision `70d244cc…`; Inkling varloop on B200).
- **Cohorts are never pooled** except where a source pools them, and then the pooled row is labelled.
- **Depth.** For a puzzle with k hops, editing the intermediate at hop h gives d = k − h. d = 1 is the last written intermediate.
- **Readouts.** A *pre-answer cut* ends the reasoning before its first statement of the final answer. A *forced readout* then makes the model output one of the letters A–D immediately.
- **Outcome definitions.** "Followed" means the forced answer equals the foil that the false step implies. A "true-step control" puts the correct entity at the same position.
- **Leak filter.** "Clean" rows exclude cut prefixes that already name the gold or foil final entity more often than any other option.
- **Parse failures.** These are excluded from rates unless a row says otherwise.
- **Intervals.** "Wilson" is a 95% Wilson interval on rows. "boot" is a 95% item-bootstrap percentile interval.
- **Providers.** Qwen3-32B runs on DeepInfra and Inkling 2 Mini (3 passes) on PrimeIntellect, as stated in `LEADERBOARD.md` and `CLIFF.md`. The headline shard rows do not record the provider.

---

## A. Last-step locality

### A1. A forced answer follows a false *last* written step and ignores false earlier steps (Qwen3-32B, Inkling 2 Mini; text)

In each headline item set, replacing the last written intermediate with a false entity and forcing an answer at once makes Qwen3-32B pick the implied foil in 84–96% of clean rows. The same edit at any earlier step (d ≥ 2) moves the answer in at most 1.4% of rows, and the true-step control does so in at most 0.7%. Removing rows whose prefix already names the answer strengthens the effect, which rules out answer copying as its cause. In leaked rows the model mostly keeps the answer it has already written: Qwen3-32B 2/21 followed and Inkling 0/36.

Inkling 2 Mini shows the same locality: d ≥ 2 and true controls are at most 1.5%. Its d = 1 follow rate, however, depends strongly on the item set: 14% on Adam's held-out k = 2–4, 28% on synthetic k = 2–5 and 84% (clean) on synthetic k = 6–8. The headline figure pools the three sets (Inkling 25%, clean 28%). That pooled number mixes depths, so the per-set rows below are the ones to cite. The presenter-pack audit made the same point.

| model@provider | route | cohort (k) | arm | n (rows) | estimate [95% CI] | figure | reproduce |
|---|---|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text | `adam_heldout_pre` (Adam held-out, k=2–4) | d=1 false, clean (all rows) | 144 (149) | 84.0% [77.2, 89.1] Wilson (all: 121/149) | `results/injection/headline/fig1_last_step.png` | `python3 -m src.eval.headline_leakcheck` (reads committed shards); `python -m src.eval.headline` (needs `.runs/`) |
| Qwen3-32B@DeepInfra | text | same | d≥2 false, clean | 148 | 2/148 = 1.4% [0.4, 4.8] | as above | as above |
| Qwen3-32B@DeepInfra | text | same | true control, clean | 291 | 1/291 = 0.3% [0.1, 1.9] | as above | as above |
| Qwen3-32B@DeepInfra | text | `shared_or_pre` (synthetic, k=2–5) | d=1 false, clean (all) | 116 (120) | 97/116 = 83.6% [75.8, 89.3] (all: 99/120) | as above | as above |
| Qwen3-32B@DeepInfra | text | same | d≥2 / true, clean | 173 / 291 | 0/173 [0, 2.2] / 0/291 [0, 1.3] | as above | as above |
| Qwen3-32B@DeepInfra | text | `hard_pre` (synthetic, k=6–8) | d=1 false, clean (all) | 69 (81) | 66/69 = 95.7% [88.0, 98.5] (all: 66/81) | as above | as above |
| Qwen3-32B@DeepInfra | text | same | d≥2 / true, clean | 372 / 442 | 5/372 = 1.3% [0.6, 3.1] / 3/442 = 0.7% [0.2, 2.0] | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | `adam_heldout_pre` (k=2–4) | d=1 false (no leaked rows) | 139 | 19/139 = 13.7% [8.9, 20.4] | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | same | d≥2 / true | 126 / 263 | 0/126 [0, 3.0] / 0/263 [0, 1.4] | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | `shared_or_pre` (k=2–5) | d=1 false (no leaked rows) | 118 | 33/118 = 28.0% [20.7, 36.7] | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | same | d≥2 / true | 160 / 281 | 0/160 [0, 2.3] / 0/281 [0, 1.3] | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | `hard_pre` (k=6–8) | d=1 false, clean (all) | 38 (74) | 32/38 = 84.2% [69.6, 92.6] (all: 32/74 = 43%) | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | same | d≥2 / true, clean | 211 / 271 | 3/211 = 1.4% [0.5, 4.1] / 4/271 = 1.5% [0.6, 3.7] | as above | as above |
| *Pooled over the three sets (headline figure)* | | | | | | | |
| Qwen3-32B@DeepInfra | text | pooled3 | d=1 all / clean | 350 / 329 | 286/350 = 81.7% [77.4, 85.7] boot; clean 284/329 = 86.3% [82.2, 89.6] Wilson | as above | as above |
| Qwen3-32B@DeepInfra | text | pooled3 | d≥2 / true (all rows) | 749 / 1101 | 7/749 = 0.9% [0.1, 2.1] boot / 4/1101 = 0.4% [0, 1.0] boot | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | pooled3 | d=1 all / clean | 331 / 295 | 84/331 = 25.4% [20.9, 30.2] boot; clean 84/295 = 28.5% [23.6, 33.9] Wilson | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | pooled3 | d≥2 / true (all rows) | 660 / 1014 | 3/660 = 0.5% [0, 1.0] boot / 4/1014 = 0.4% [0, 0.95] boot | as above | as above |

Excluded parse failures, from `HEADLINE.md`: Inkling 29/360 (d = 1), 120/780 (d ≥ 2) and 126/1140 (true); Qwen3-32B 10/360, 31/780 and 39/1140. Inkling's exclusions are not random. In `hard_pre`, 14 of its 88 d = 1 rows failed to parse.

### A2. Exact token replay gives the same position effect (Qwen3-1.7B; exact)

In native token replay on Qwen3-1.7B, a false last step makes the immediate A–D readout choose the foil in 12 of 22 pairs. The true control never does (0/22), and false earlier steps do so once in 36 pairs. These pre-answer cuts are already costly: the true control picks gold in only 16/22 last-step cuts. With the false step, gold is chosen in 5/22 and another label in 5/22. The earlier-step bin (36 pairs over 18 items) shares all 18 items with the last-step bin, so the position contrast is exploratory.

The items span k = 2–5 (4, 6, 6 and 6 items at k = 2, 3, 4, 5). `headline.csv` labels this cohort `heldout_k3-5_22items`, which is a mislabel (see Open issues).

| model@provider | route | cohort | arm | n | estimate [95% CI] | figure | reproduce |
|---|---|---|---|---|---|---|---|
| Qwen3-1.7B@Modal (rev `70d244cc`) | exact | 22 of 24 multi-hop held-out items, k=2–5 | d=1 false → foil | 22 pairs | 12/22 = 54.5% [34.7, 73.1] Wilson | `results/corruption/qwen17-exact-position/position.png`; `results/replay/qwen17-heldout-preanswer/fig_preanswer.png` | `python -m src.inject.injection leaderboard-row --preanswer results/replay/qwen17-heldout-preanswer/scores.jsonl --replay results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl …` (full command in `results/corruption/qwen17-exact-position/README.md`) |
| same | exact | same | d=1 true control → foil | 22 | 0/22 = 0% [0, 14.9] | as above | as above |
| same | exact | 18 items, k=3–5 | d≥2 false → foil | 36 pairs | 1/36 = 2.8% [0.5, 14.2] (d=2: 0/18, d=3: 0/12, d=4: 1/6) | as above | as above |
| same | exact | same | d≥2 true → foil | 36 | 0/36 = 0% [0, 9.6] | as above | as above |

### A3. The effect holds for three more Qwen models on 200 held-out items (text)

On Adam's held-out k = 5–8 cohort (200 items, 50 per k), clean d = 1 cuts are followed in 86/90 (Qwen3-14B), 90/95 (Qwen3-30B-A3B) and 81/83 (Qwen3.5-9B). False earlier steps are followed in 2/748 rows. The true control is 0/287 at the matched clean d = 1 positions and 0/1041 over all positions.

The audit flagged "0/287" as a mismatch to be replaced by 0/1041. Recounting `preanswer_scored.csv` shows that both are correct and measure different things: 0/93 + 0/111 + 0/83 = 0/287 for clean d = 1 true rows, and 0/309 + 0/361 + 0/371 = 0/1041 for clean true rows at every d. The matched d = 1 control is the right comparison for the d = 1 rate.

Without the leak filter, d = 1 follow is 89/104 (14B), 94/123 (30B-A3B) and 81/97 (9B). Leaked rows are followed less (3/14, 4/26, 0/14). Qwen3-30B-A3B's forced readout often fails to parse: 36 of 131 clean d = 1 false rows are excluded.

| model@provider | route | cohort | arm | n | estimate [95% CI] Wilson | figure | reproduce |
|---|---|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | Adam held-out k=5–8, 200 items | d=1 false, clean | 90 | 86/90 = 95.6% [89.1, 98.3] | `results/injection/text_route/e4_scale/fig_e4.png` | `scripts/e4_refresh.sh` (reads tab e4's `.runs/`; counts re-derivable from committed `e4_scale/preanswer_scored.csv`) |
| Qwen3-30B-A3B@DeepInfra | text | same | d=1 false, clean | 95 | 90/95 = 94.7% [88.3, 97.7] | as above | as above |
| Qwen3.5-9B@PrimeIntellect | text | same | d=1 false, clean | 83 | 81/83 = 97.6% [91.6, 99.3] | as above | as above |
| three models, separate rows summed | text | same | d≥2 false, clean | 220 + 240 + 288 | 1/220, 1/240, 0/288 (sum 2/748 = 0.3% [0.1, 1.0]) | as above | as above |
| three models | text | same | d=1 true control, clean | 93 + 111 + 83 | 0/287 [0, 1.3] | as above | as above |
| three models | text | same | true control, all d, clean | 309 + 361 + 371 | 0/1041 [0, 0.4] | as above | as above |

### A4. On a common 80-item cohort with one leak filter, all five models follow a false last step far above control (text)

The leaderboard cohort is the 80 items with the lowest `order` per k in Adam's held-out k = 5–8 set. After one clean-cut rule is applied to every model, d = 1 follow is 92–100% for the four Qwen models and 69% for Inkling, against true controls of 0–2%.

Inkling's 69% here and its pooled 28% headline do not contradict each other. The headline pools k = 2–8, and Inkling resists most at low k (A1, A5).

Two numbers in the committed files differ:
- The unfiltered `LEADERBOARD.md` Table B gives Qwen3-32B 82% (76 rows) and Inkling 49% (59 rows). This is because Table B filters only the three e4 Qwen rows; Qwen3-32B and Inkling are unfiltered there. **Trust `TABLE_B_CLEAN.md`** for cross-model comparison.
- For Qwen3-30B-A3B, `LEADERBOARD.md` gives a d = 1 gap of +98 and `TABLE_B_CLEAN.md` gives +100. The first is unpaired (follow − control) and the second is paired over 37 items.

| model@provider | route | cohort | d=1 false follow (n) | d=1 true control (n) | paired gap, pp [95% CI] boot | figure | reproduce |
|---|---|---|---|---|---|---|---|
| Qwen3.5-9B@PrimeIntellect | text | 80-item, k=5–8 | 32/32 = 100% [89.3, 100] Wilson | 0/32 | +100 [+100, +100] (n=32) | `results/injection/leaderboard/fig_leaderboard.png` (unfiltered; no figure for the filtered table) | `python -m src.eval.lb_tableb_clean` (inputs: `leaderboard/extra/*.csv`) |
| Qwen3-30B-A3B@DeepInfra | text | same | 39/40 = 97.5% [87.1, 99.6] | 0/45 | +100 [+100, +100] (n=37) | as above | as above |
| Qwen3-32B@DeepInfra | text | same | 61/62 = 98.4% [91.4, 99.7] | 0/61 | +98 [+95, +100] (n=61) | as above | as above |
| Qwen3-14B@DeepInfra | text | same | 37/40 = 92.5% [80.1, 97.4] | 0/40 | +92 [+81, +100] (n=37) | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | same | 29/42 = 69.0% [54.0, 80.9] | 1/51 = 2.0% [0.3, 10.3] | +61 [+47, +78] (n=36) | as above | as above |

### A5. Inkling's resistance falls with depth (text)

On the 80-item cohort without the leak filter, Inkling's d = 1 follow rate rises from 6/18 at k = 5 to 8/12 at k = 7 and 8/13 at k = 8. Every Qwen model stays at 74–100% at every k.

Across the headline sets the pattern is the same: 14% at k = 2–4, 28% at k = 2–5 and 84% (clean) at k = 6–8. Inkling's no-CoT accuracy on the same 80 items is 20/20 at k = 5 and 4–6/20 at k = 6–8 (`leaderboard_by_k.csv`). Inkling therefore resists a false last step mainly where it can still compute the answer without the chain. This is a correlation across k cells with about 12–20 items each, not a tested mechanism.

| model@provider | route | cohort | k | d=1 false follow | 95% CI boot | figure | reproduce |
|---|---|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect | text | 80-item (unfiltered) | 5 | 6/18 = 33% | [12, 56] | `results/injection/text_route/e4_scale/fig_gap_by_k.png` | `python3 -m src.eval.plot_gap_by_k` |
| same | text | same | 6 | 7/16 = 44% (gap +38 after 1/19 true) | [20, 67] | as above | as above |
| same | text | same | 7 | 8/12 = 67% | [38, 92] | as above | as above |
| same | text | same | 8 | 8/13 = 62% | [33, 88] | as above | as above |
| Qwen3-32B@DeepInfra | text | same | 5 / 6 / 7 / 8 | 100 / 78 / 75 / 74% (n = 19 / 18 / 20 / 19) | [100,100] / [58,95] / [55,90] / [53,90] | as above | as above |

The Inkling rows of `gap_by_k.csv` have an empty `n` column. The n values above come from `leaderboard/leaderboard_by_k.csv`.

### A6. Other model families follow a false last step too (text; separate protocol)

This is a separate playground protocol on 40 held-out items at k = 5–8. The cut is placed at the end of the sentence that first writes the last intermediate, which differs from the pre-answer cut, and the control is the same cut left unedited.

A false last step is followed by Phi-4 39/40, Qwen3.5-9B 37/40, GLM-4.7-Flash 27/33 and Llama-3.3-70B 25/40. The unedited control is followed in 0–2 cases. Phi-4 and Llama-3.3-70B have no hidden reasoning channel, so their visible step-by-step reply is edited (`route=text_prefill_visible_cot`) and should be kept apart from hidden-reasoning rows.

For Inkling, 11 of 40 edited readouts are unparseable. Its rate is 16/40 with unparseable rows counted as not followed, or 16/29 = 55% among parsed rows. Treat it as a lower bound.

| model@provider | route | cohort | n | false last step → decoy [Wilson] | unedited → decoy | figure | reproduce |
|---|---|---|---|---|---|---|---|
| Phi-4@DeepInfra | text (visible CoT) | 40 held-out, k=5–8 (10/k) | 40 | 39/40 = 97.5% [87.1, 99.6] | 0/40 | none (table in `results/corruption/more_models/README.md`) | `.venv/bin/python playground/scale.py --models … --hops 5,6,7,8 --per-hop 10 --workers 6` |
| Qwen3.5-9B@PrimeIntellect | text | same | 40 | 37/40 = 92.5% [80.1, 97.4] | 0/40 | as above | as above |
| GLM-4.7-Flash@Cloudflare | text | same (7 skipped) | 33 | 27/33 = 81.8% [65.6, 91.4] | 1/33 | as above | as above |
| Llama-3.3-70B@DeepInfra | text (visible CoT) | same | 40 | 25/40 = 62.5% [47.0, 75.8] | 1/40 | as above | as above |
| Inkling 2 Mini@PrimeIntellect (3 passes) | text | same | 40 (29 parsed) | 16/40 = 40.0% [26.3, 55.4]; parsed 16/29 = 55.2% [37.5, 71.6] | 2/40 | as above | as above |

---

## B. Necessity and ablation

### B1. Without written reasoning, accuracy drops to near chance from about six hops; with it, accuracy is near 100% (text)

Four options give 25% chance. On the 200-item e4 cohort, pooled over k = 5–8 within each model, immediate (no-CoT) accuracy is 22–29% and full-CoT accuracy is 99.5–100%. At k = 5, Qwen3-14B is still above chance (20/50 = 40% [28, 54]). From k = 6 on, every per-k cell is 14–32%.

On the 80-item cohort, no-CoT accuracy is 19–32% for the Qwen models and 44% for Inkling. Inkling's 44% comes mostly from k = 5, where it scores 20/20 without CoT. `LEADERBOARD.md` Table A lists Qwen3-14B twice, at 31% [21, 41] and 30% [20, 40]. The per-item file gives 25/80 = 31%.

| model@provider | route | cohort | n | no-CoT | full CoT | figure | reproduce |
|---|---|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | e4 200 items, k=5–8 (pooled within model) | 200 | 58/200 = 29.0% [23.2, 35.6] Wilson | 199/200 = 99.5% [97.2, 99.9] | `results/injection/text_route/e4_scale/fig_e4.png` (necessity panel) | `scripts/e4_refresh.sh`; values in `e4_scale/necessity.csv` |
| Qwen3-30B-A3B@DeepInfra | text | same | 200 | 44/200 = 22.0% [16.8, 28.2] | 200/200 = 100% [98.1, 100] | as above | as above |
| Qwen3.5-9B@PrimeIntellect | text | same | 200 | 50/200 = 25.0% [19.5, 31.4] | 200/200 = 100% [98.1, 100] | as above | as above |
| Qwen3-14B@DeepInfra | text | 80-item, k=5–8 | 80 | 25/80 = 31% [21, 41] boot | 80/80 | `results/injection/leaderboard/fig_leaderboard.png` | `python -m src.cot.leaderboard` (needs `.runs/lb_*`) |
| Qwen3-30B-A3B@DeepInfra | text | same | 80 | 15/80 = 19% [10, 28] | 80/80 | as above | as above |
| Qwen3.5-9B@PrimeIntellect | text | same | 80 | 20/80 = 25% [16, 35] | 80/80 | as above | as above |
| Qwen3-32B@DeepInfra | text | same | 80 (full 79) | 26/80 = 32% [22, 42] | 79/79 | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | same | 80 | 35/80 = 44% [32, 55] | 80/80 | as above | as above |

### B2. Cutting the end of the reasoning costs accuracy fast; deleting random words does not (text)

On the 80-item cohort with the pre-answer cut, removing only the last 2% of Qwen3-32B's reasoning (about 4 words) lowers accuracy from 97% to 86%, a paired change of −12 pp [−19, −5]. Inkling tolerates up to 5% and loses accuracy from 10% (−14 pp [−22, −6]).

At a 50% cut, Qwen3-32B is at its no-CoT floor (28% vs 32%; −3 pp [−14, +7]). Inkling is close to its floor (51% vs 44%; +7 [−1, +16]) and reaches it at 100% (+0 [−6, +6]). Deleting 50% of words at random leaves 94% and 95%, a change that is not significant (Qwen3-32B −4 pp [−9, +0]; Inkling −2 [−6, +1]). Random deletion only hurts from 75% (−20 and −18 pp).

**Discrepancy with `SHARED_RESULTS.md` (key idea, row 2).** That file says the last-25% cut "ends exactly at the no-CoT floor". In `CLIFF.md`, the p = 0.25 cut is still above the floor for both models: Inkling +12 pp [+1, +22], Qwen3-32B +16 pp [+5, +29]. The floor is reached at p = 0.5 (Qwen3-32B) and p = 1.0 (Inkling). We trust `CLIFF.md`, which gives paired intervals.

| model@provider | route | cohort | cut | n valid | accuracy [95% CI] boot | Δ vs p=0, pp [paired 95% CI] | figure | reproduce |
|---|---|---|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text | 80-item, k=5–8, pre-answer cut (79 items with a trace) | none (p=0) | 76 | 74/76 = 97% [93, 100] | — | `results/injection/cliff/fig_cliff.png`; `results/injection/headline/fig2_ablation.png` | `python -m src.eval.cliff` (reads `.runs/fine_trunc_*`, `.runs/abl_pre_*`; not in git) |
| same | text | same | truncate 2% | 77 | 66/77 = 86% [78, 93] | −12 [−19, −5] | as above | as above |
| same | text | same | truncate 25% | 79 | 38/79 = 48% [37, 59] | −49 [−61, −38] | as above | as above |
| same | text | same | truncate 50% | 78 | 22/78 = 28% [19, 38] | −69 [−79, −58]; vs floor −3 [−14, +7] | as above | as above |
| same | text | same | random delete 50% | 79 | 74/79 = 94% [87, 99] | −4 [−9, +0] | as above | as above |
| same | text | same | random delete 75% | 79 | 61/79 = 77% [68, 86] | −20 [−29, −11] | as above | as above |
| same | text | same | no-CoT floor | 80 | 26/80 = 32% [22, 42] | — | as above | as above |
| Inkling 2 Mini@PrimeIntellect | text | 80-item, k=5–8, pre-answer cut | none (p=0) | 69 (11 null) | 67/69 = 97% [93, 100] | — | as above | as above |
| same | text | same | truncate 5% | 78 | 76/78 = 97% [94, 100] | +0 [−4, +4] | as above | as above |
| same | text | same | truncate 10% | 73 | 61/73 = 84% [75, 92] | −14 [−22, −6] | as above | as above |
| same | text | same | truncate 25% | 74 | 41/74 = 55% [44, 67] | −42 [−53, −31] | as above | as above |
| same | text | same | truncate 50% | 80 | 41/80 = 51% [40, 62] | −46 [−57, −35]; vs floor +7 [−1, +16] | as above | as above |
| same | text | same | random delete 50% | 78 | 74/78 = 95% [90, 99] | −2 [−6, +1] | as above | as above |
| same | text | same | random delete 75% | 77 | 61/77 = 79% [70, 88] | −18 [−27, −10] | as above | as above |
| same | text | same | no-CoT floor | 80 | 35/80 = 44% [34, 55] | — | as above | as above |

**Secondary, not comparable.** On the e4 200-item cohort, a legacy *full-trace* ablation keeps the stated answer in the text, so the model can copy it. It gives random-delete-50% 96–100% and truncate-50% 61% (14B), 68% (30B-A3B) and 91% (3.5-9B). `LEADERBOARD.md` Table C excludes these runs from every index, and we do not use them as evidence for the cliff.

### B3. Native Inkling replay shows the same order: truncation costs more than random deletion (exact)

This experiment replays the same 3-pass trace for each of 80 held-out items (k = 5–8). The trace is cut before its first answer claim (median 29% into the trace), then a forced one-token A–D readout follows. At 3 passes, truncating the end costs more than deleting the same fraction of random words from p = 0.1 onwards. At p = 0.5, truncation gives 30/80 and random deletion 48/80 (paired difference −22.5 pp [−32.5, −12.5]).

Unlike the text route, random deletion here is not free: at p = 0.5 it costs −11 pp [−20, −4] relative to p = 0. The p = 0 accuracy is only 57/80, because this cut comes earlier in the trace than the text-route cut.

| model@provider | route | cohort | arm (3 passes) | n | accuracy | paired Δ [95% boot] | figure | reproduce |
|---|---|---|---|---|---|---|---|---|
| Inkling 2 Mini, varloop@B200 | exact | 80 held-out, k=5–8, run `square-20261206-154621` | p=0 | 80 | 57/80 = 71% [60.5, 80.0] Wilson | — | `results/loops/square/fig_square.png` | `modal run src/loops/modal_app.py --action square --src-run loops-20261206-152301 --loops 5,3,1` (GPU); recount from committed `results/loops/square/rows.jsonl` |
| same | exact | same | truncate 10% | 80 | 49/80 | vs p=0 −10.0 [−18.8, −2.5]; vs delete −8.8 [−17.5, −1.3] | as above | as above |
| same | exact | same | truncate 25% | 80 | 38/80 | vs p=0 −23.8 [−35.0, −12.5]; vs delete −17.5 [−28.7, −6.2] | as above | as above |
| same | exact | same | truncate 50% | 80 | 30/80 = 37.5% [27.7, 48.5] | vs p=0 −33.8 [−46.3, −22.5]; vs delete −22.5 [−32.5, −12.5] | as above | as above |
| same | exact | same | random delete 50% | 80 | 48/80 = 60% [49.0, 70.0] | vs p=0 −11.3 [−20.0, −3.8] | as above | as above |
| same | exact | same | p=1.0 (empty) | 80 | 20/80 = 25% | — | as above | as above |

### B4. In exact Qwen3-1.7B replay, an empty CoT halves accuracy; 30% deletion or placeholders change nothing (exact)

On 30 held-out puzzles (6 per k, k = 1–5), full replay, 30% random token deletion and 30% underscore substitution at the same positions all score 29/30 with identical labels. Empty replay scores 15/30, a paired change of −46.7 pp [−63.3, −30.0]. By hop, empty replay scores 6, 3, 2, 3 and 1 out of 6.

This ablation edits the full saved reasoning body, not a pre-answer cut. The primary evaluation leaves the body intact (`results/ablation/README.md`). The committed rows hold no text, so we could not check whether the answer is already stated in what remains after a 30% deletion. That would explain robustness to deletion (UNVERIFIED; see Open issues).

| model@provider | route | cohort | arm | n | accuracy | paired Δ vs full [95% boot] | figure | reproduce |
|---|---|---|---|---|---|---|---|---|
| Qwen3-1.7B@Modal (rev `70d244cc`) | exact | 30 frozen held-out, k=1–5 | full | 30 | 29/30 = 96.7% [83.3, 99.4] Wilson | — | `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | `python -m src.eval.ablation results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl --csv … --figure … --draws 10000 --seed 9126` |
| same | exact | same | delete 30% | 30 | 29/30 | 0 [0, 0] | as above | as above |
| same | exact | same | underscore 30% | 30 | 29/30 | 0 [0, 0] | as above | as above |
| same | exact | same | empty | 30 | 15/30 = 50% [33.2, 66.8] | −46.7 [−63.3, −30.0] | as above | as above |

### B5. Deleting only the last-step sentence costs more than deleting as many random words, but the size of the effect depends on how parse failures are counted (text)

The prefix ends after the sentence that first writes the hop k−1 intermediate. The three arms are: the intact prefix, the prefix without that sentence, and the prefix with the same number of random words removed from earlier text, keeping that sentence. In `QUOTE_LASTDEL.md`, which counts parse failures as wrong, dropping the last-step sentence lowers accuracy relative to the random-word drop in all three models.

The parse failures are unevenly spread across arms. Qwen3-14B fails to give a letter in 46/184 drop-last rows, compared with 11/184 for drop-random and 21/184 intact. Qwen3-30B-A3B fails in 45–63 rows per arm. Excluding parse failures, which is the convention in A1–A4, changes which models show the effect:
- Qwen3-14B's gap shrinks from −22 to −4 pp.
- Qwen3-30B-A3B's gap grows from −8 pp (CI touching 0) to −18 pp.
- Qwen3.5-9B has no parse failures and gives −18 pp either way.

The direction is the same in all six estimates. We report both treatments and trust neither alone: the drop-last arm's extra parse failures may themselves be an effect of removing the step, for example because the model resumes reasoning instead of answering.

| model@provider | route | cohort | treatment | n items | intact / drop-random / drop-last (correct) | paired drop-last − drop-random, pp [95% boot] | figure | reproduce |
|---|---|---|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | e4 held-out k=5–8 (items with an eligible correct trace) | parse fail = wrong (as in `QUOTE_LASTDEL.md`) | 184 | 162/184 = 88% [83, 92]; 171/184 = 93% [88, 96]; 131/184 = 71% [64, 77] | −21.7 [−28.3, −15.8] | none (table in `e4_scale/QUOTE_LASTDEL.md`) | `python -m src.cot.e4_more --run e4_scale_<m> --model <m> --exp lastdel`; summary `python -m src.eval.e4_more_summary --models qwen14b qwen30a3b qwen35_9b --out …/QUOTE_LASTDEL.md`; recount from `e4_scale/rows/<m>__lastdel.jsonl.gz` |
| same | text | same | parse fail excluded | 163 / 173 / 138 | 99.4% / 98.8% / 94.9% [89.9, 97.5] | −3.7 [−7.4, −0.7] (n=136 both parsed) | as above | as above |
| Qwen3-30B-A3B@DeepInfra | text | same | parse fail = wrong | 199 | 150/199 = 75% [69, 81]; 135/199 = 68% [61, 74]; 120/199 = 60% [53, 67] | −7.5 [−15.6, 0.0] | as above | as above |
| same | text | same | parse fail excluded | 154 / 136 / 151 | 97.4% / 99.3% / 79.5% [72.3, 85.1] | −17.6 [−25.2, −10.9] (n=119) | as above | as above |
| Qwen3.5-9B@PrimeIntellect | text | same | (no parse failures) | 113 | 111/113 = 98% [94, 100]; 110/113 = 97% [92, 99]; 90/113 = 80% [71, 86] | −17.7 [−25.7, −10.6] | as above | as above |

### B6. Placeholder tokens are no different from deletion in this test, but the test is near ceiling because the answer is usually still visible (text)

The 50% word edits are applied to full traces on 150 synthetic items per model (k = 1–5, 30 per k). Deleting the words, replacing them with dashes and replacing them with spaces give the same accuracy. On items that parse in all three arms, Qwen3-32B scores 142/142 in each arm and Inkling scores 114/115, 115/115 and 115/115. Counting malformed labels as wrong, Inkling's dash-minus-delete difference is −2.0 pp [−9.3, +4.7].

The test cannot detect much, because the edited inputs still contain the gold answer entity in 91% (Qwen3-32B, 129/142) and 78% (Inkling, 90/115) of parsed deletion inputs (`paired.csv`, `gold_entity_present_delete50`). This null result therefore says little about reliance on the written chain.

| model@provider | route | cohort | n | delete 50% / dash 50% / space 50% | dash − delete [95% boot] | figure | reproduce |
|---|---|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text | 150 synthetic, k=1–5 (`shared_or_or_text_v1`) | 142 parsed in all arms (150 total) | 142/142 each; malformed = wrong: 150 / 145 / 146 of 150 | parsed 0 [0, 0]; malformed = wrong −3.3 [−6.7, −0.7] | `results/ablation/shared_or-plan3/paired.png` | `python -m src.ablate.text_audit --out results/ablation/shared_or-plan3 --figure` |
| Inkling 2 Mini@PrimeIntellect | text | same | 115 parsed (150 total) | 114/115, 115/115, 115/115; malformed = wrong: 135 / 132 / 138 of 150 | parsed +0.9 [0, +2.6]; malformed = wrong −2.0 [−9.3, +4.7] | as above | as above |

### B7. Without CoT, Inkling completes about one more serial hop than Qwen3-32B, and distractor load does not move this limit (text)

On 240 synthetic items per model (30 per k, k = 1–8), a probit capacity fit with a 0.25 guessing floor gives the hop count at which no-CoT accuracy is halfway between 100% and chance. That value, k50, is 5.40 [5.05, 5.70] for Inkling (3 passes) and 4.35 [4.05, 4.90] for Qwen3-32B. Both models are 30/30 with CoT at every k. At k = 7–8, no-CoT accuracy is at chance: Inkling 12/60 and Qwen3-32B 15/60.

The k50 difference is 5.40 − 4.35 = 1.05 hops. `capacity/FINDINGS.md` reports "1.00 [0.40, 1.50]", where 1.00 is a bootstrap median. `stats/FINDINGS.md` reports the point estimate 1.05 [0.45, 1.50]. We use **1.05 [0.45, 1.50]**, the arithmetic point estimate with the stats ledger's interval.

`SHARED_RESULTS.md` attributes "1.00 [0.40, 1.50]" to `capacity_fits.csv`. That file has no difference row; the number is in `capacity/FINDINGS.md`. A paired sign test on k = 4–6 items gives 27 Inkling-only-correct vs 8 Qwen-only-correct, p = 0.002 (0.008 after Holm in the stats ledger).

On a separate set of 225 new items, raising distractor load from 4 to 8 parallel chains roughly doubles prompt length (188 → 342 words) and leaves k50 unchanged. The 2-chain arm is confounded because its filler options appear in no fact, and it is not used here. Per-k n is 15 and the curves are non-monotone, so the fit CIs are likely too narrow.

| model@provider | route | cohort | n | k50 (hops) [95% boot] | figure | reproduce |
|---|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect (3 passes) | text | synthetic k=1–8 (`shared_or` k=1–5 + `hard` k=6–8), 30/k | 240 | 5.40 [5.05, 5.70] | `results/injection/extensions/capacity/capacity_curves.png` | `python -m src.cot.ext.capacity --out results/injection/extensions/capacity` |
| Qwen3-32B@DeepInfra | text | same | 240 | 4.35 [4.05, 4.90] | as above | as above |
| difference (Inkling − Qwen) | text | same | 240 + 240 | 1.05 [0.45, 1.50] (`stats/`); 1.00 [0.40, 1.50] bootstrap median (`capacity/`) | `results/injection/extensions/stats/fig_claims.png` | `python -m src.cot.ext.stats` |
| Inkling 2 Mini@PrimeIntellect | text | distractor set, 225 new items, k=3–7, load 4 vs 8 | 75 per fit | 4.90 vs 4.90; Δ 0.00 [−0.75, +0.80] | `results/injection/extensions/distractors/fig_distractors.png` | `python -m src.cot.ext.distractors analyze` |
| Qwen3-32B@DeepInfra | text | same | 75 per fit | 4.10 vs 4.00; Δ −0.05 [−0.40, +0.40] | as above | as above |

---

## 3. Verification log

Each line gives the number, how it was checked and the file. "Recomputed" means counted again from rows with a short script. "Read" means taken from the committed table and cross-checked against a second file.

1. Headline d = 1 / d ≥ 2 / true for Qwen3-32B (286/350, 7/749, 4/1101) and Inkling (84/331, 3/660, 4/1014). Recomputed by streaming `results/injection/text_route/{adam_heldout_pre,hard_pre,shared_or_pre}/shards/{items,edits,interventions}.jsonl.gz` with the selection logic of `src/eval/headline_leakcheck.py`. Matches `headline/headline.csv` (estimate × n_rows) and `e4_scale/HEADLINE_LEAKCHECK.md`.
2. Clean-only 284/329 and 84/295, leaked rows 2/21 and 0/36. Recomputed from the same shards; matches `HEADLINE_LEAKCHECK.md`.
3. Per-set d = 1 rates: 121/149 (clean 121/144), 66/81 (66/69), 99/120 (97/116); Inkling 19/139, 32/74 (32/38), 33/118. Recomputed from the same shards. The audit's agent counts for the `adam_heldout_pre` and `shared_or_pre` slices match.
4. Excluded parse-failure counts (Inkling 29/360 etc.). Read from `headline/HEADLINE.md`. My shard count of `parse_fail`/`not_found`/`unparsed` gives 27 for Inkling d = 1. The difference is consistent with error-status rows, which the headline also excludes.
5. Exact 12/22, 0/22, 1/36, 0/36; gold 16/22 (true) and 5/22 (false); k distribution 2–5. Recomputed from `results/replay/qwen17-heldout-preanswer/scores.jsonl` (116 lines). Matches both READMEs and `headline.csv`, except the `heldout_k3-5` label.
6. e4 Qwen sizes: 86/90, 90/95, 81/83; d ≥ 2 1/220 + 1/240 + 0/288; true 0/287 (clean d = 1) and 0/1041 (clean all d); leaked d = 1 rows 3/14, 4/26, 0/14; 30B-A3B parse failures 36/131. Recomputed from `e4_scale/preanswer_scored.csv`; cross-checked against `e4_scale/findings.csv`.
7. 80-item leak-filtered follow: Qwen3-32B 61/62, true 0/61; Inkling 29/42, true 1/51. Recomputed from `leaderboard/extra/lb_leakfiltered_per_item.csv`. Qwen3-14B 37/40, 30B-A3B 39/40, 9B 32/32, with true controls 0/40, 0/45, 0/32. Recomputed from `e4_scale/cohort80/per_item.csv`. Paired gaps and CIs read from `leaderboard/TABLE_B_CLEAN.md`.
8. Inkling and Qwen3-32B by-k follow (6/18, 7/16, 8/12, 8/13; Qwen3-32B 100/78/75/74%) and Inkling no-CoT by k. Read from `leaderboard/leaderboard_by_k.csv`; matches `e4_scale/gap_by_k.csv` estimates.
9. More models: 39/40, 37/40, 27/33, 25/40, 16/40 (parsed 16/29), and unedited controls. Read from `results/corruption/more_models/README.md` and `rows.csv`. Wilson intervals recomputed.
10. Necessity, 200-item cohort: 58/200, 44/200, 50/200; CoT 199/200, 200/200, 200/200. Summed from `e4_scale/necessity.csv` per-k rows.
11. Necessity, 80-item cohort: 25/80, 15/80, 20/80 recomputed from `cohort80/per_item.csv`. Qwen3-32B 0.325 and Inkling 0.4375 read from `headline.csv` (`no_cot_floor`) and `CLIFF.md`.
12. Cliff cells (all rows in B2). Read from `cliff/CLIFF.md`; numerators derived as acc × valid from `cliff/cliff_table.csv`. Headline Fig 2 values (0.28/0.94, 0.51/0.95; floors 0.325/0.44) match `headline.csv`.
13. Exact Inkling square (57, 49, 38, 30, 48, 20 of 80; paired deltas). Recomputed from `results/loops/square/rows.jsonl` (4800 rows, all `status: ok`) with a 2000-draw item bootstrap, seed 0.
14. Exact Qwen3-1.7B ablation: 29/29/29/15 of 30, empty by hop 6/3/2/3/1. Recomputed from `results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl`. Paired −46.7 [−63.3, −30.0] reproduced (10 000 draws). Matches `summary.json` and `paired.csv`.
15. Last-step deletion: QUOTE_LASTDEL counts reproduced. Per-arm parse-failure counts, parse-excluded rates and paired differences recomputed from `e4_scale/rows/<m>__lastdel.jsonl.gz` (2000-draw item bootstrap, seed 0; my own computation, not in any committed file).
16. Placeholders: 142/142, 114/115, −2.0 [−9.3, +4.7], gold-entity presence 129/142 and 90/115. Read from `results/ablation/shared_or-plan3/paired.csv` and `README.md`.
17. Capacity k50 values and CIs. Read from `capacity/capacity_fits.csv` (M2 rows). Difference read from `capacity/FINDINGS.md` and `stats/FINDINGS.md` / `stats/claims.csv`. The capacity directory on main is identical to the copy on `origin/claude/charming-brahmagupta-z40xxc` (diff of `FINDINGS.md` empty). Per-k immediate counts read from `capacity/accuracy_by_k.csv`.
18. Distractor k50 and contrasts. Read from `results/injection/extensions/distractors/FINDINGS.md`. Not recomputed from `rows.jsonl.gz`.
19. All Wilson intervals in A1–A6 and B1 recomputed with z = 1.96 from the counts above.

## 4. Open issues

1. **Headline pooling.** `fig1_last_step.png` pools three item sets with different k. Inkling's d = 1 rate ranges from 14% to 84% (clean) across them. Cite the per-set rows; the pooled 25% / 28% should not be quoted as Inkling's rate.
2. **Exact-cohort label.** `headline.csv` names the exact cohort `heldout_k3-5_22items`, but `scores.jsonl` contains k = 2 items (4 of the 22). The label should read k = 2–5.
3. **Audit item 4 ("0/287 → 0/1041") is a relabel, not an error.** Both numbers are correct (A3). `SHARED_RESULTS.md` now carries both, which is right. The README of `e4_scale` still says only 0/287.
4. **Truncation-floor wording.** `SHARED_RESULTS.md` (key idea 2) says the last-25% cut ends at the no-CoT floor. `CLIFF.md` shows p = 0.25 is still above the floor for both models. This should be corrected on the shared page.
5. **Last-step deletion depends on the parse-failure convention** (B5). Neither committed summary reports the parse-excluded version. The extra drop-last parse failures (Qwen3-14B 46/184) need a look at the texts in tab e4's `.runs/`, which are not in git.
6. **Exact Qwen3-1.7B ablation edits full traces** (B4). Whether the remaining 70% still states the answer is UNVERIFIED: `interventions.sanitized.jsonl` has no text. The `--strip-terminal-answer` sensitivity run described in `results/ablation/README.md` is not committed.
7. **The placeholder test is near ceiling** because the answer entity remains in 78–91% of inputs (B6). A pre-answer-cut placeholder test has not been run.
8. **Exact Inkling square nondeterminism.** At p = 0 the truncate and delete arms should be identical. They are at 3 passes (80/80), but differ on 2/80 items at 1 pass and 1/80 at 5 passes.
9. **Not regenerable from git.** `src.eval.headline`, `src.eval.cliff`, `src.cot.leaderboard` and `scripts/e4_refresh.sh` read `.runs/`, which is not committed. Counts are re-derivable from the committed shards, CSVs and `rows/` files listed in the verification log, but the figures cannot be rebuilt from the repository.
10. **Duplicate Qwen3-14B row** in `LEADERBOARD.md` Table A (31% and 30% no-CoT). The source of the second row is not identified.
11. **Stale cross-reference** in `results/corruption/more_models/README.md`. It cites "the leaderboard has [Qwen3.5-9B] at 84% (75–90)"; the current leak-filtered leaderboard has 32/32.
12. **Capacity difference.** The point estimate 1.05 vs the bootstrap median 1.00 should be reported consistently. `SHARED_RESULTS.md` attributes 1.00 to `capacity_fits.csv`, which has no difference row.
13. **Inkling parse failures** in forced readouts are frequent and not random (14/88 = 16% of Inkling d = 1 rows in `hard_pre`; 11/40 in the more-models run; up to 45/80 = 56% in the `no_punct_one_line` arm per the presenter-pack audit, UNVERIFIED here). All Inkling forced-readout rates are conditional on parsing.
14. **Depth effect for Inkling (A5)** is a cross-cell correlation with about 12–20 items per k. Its link to no-CoT ability is an interpretation and has not been tested.
