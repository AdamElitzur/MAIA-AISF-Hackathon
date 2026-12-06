# Presenter pack audit: 22 read-only agents, 20:52Z

Draft for the Lead and tab e4 (single writer of `results/SHARED_RESULTS.md`). Nothing here changes the shared page; corrections go to tab e4 by board note.
Each agent read the committed files and shards on main (some branch-only files via `git show`), recomputed counts where it could, and ran no models. `.runs/` is not in git, so no figure was regenerated.

## 1. Verification of SHARED_RESULTS.md, section by section

Most numbers recompute exactly. Tab e4 applied all 8 corrections below to SHARED_RESULTS.md at f88a98a:

1. **One-sentence result:** "2.6% (Qwen3-32B) to 5.9% (Inkling) after one false step" mixes metrics. Qwen's single-step rate is **1.7%** (15/888); 2.6% is the re-imposed rate. Use **1.7–5.9%**.
2. **§C:** Inkling "cut 61/95 vs fresh 105/105" pairs two cohorts. The matched mechanism cut is **65/105** vs 105/105.
3. **§E:** two-step chain is now **25.7% / 15.5% / 69.6%** (was 25.5/14.8, stale); single-step 30B-A3B **3.3%** (was 3.1). Loops at 1 pass are not 79–80/80: no_punct 76/80, mask_entities 49/80 (Milly's note c0d36ee asks for this).
4. **§A:** Qwen sizes true control is **0/1041**, not 0/287.
5. **§B:** no-CoT 22–29% is the **200-item** e4 cohort pooled over k=5–8, not "80/200".
6. **§F:** closed-book Inkling deficit is *not* explained by the token cap: the 16k rerun still gives 0.429 with 49.6% parse failures.
7. **Caveats:** Inkling parse failures reach **~56%** (no_punct_one_line 45/80), not "up to a third". "Qwen3 82–98%": 98% is Qwen3.5-9B; Qwen3 sizes top at 96%.
8. **§D wording:** "every written step stays true" is not checked in the data; say "the written steps are the model's own, unedited" and note the counts keep only prefixes that have not yet written the answer.

### F, G, caveats, one-sentence result
- MATCH: MuSiQue 9/9; closed-book Qwen 0.733 vs 0.725 (holds only at the default cap; 16k rerun 0.800 vs 0.692); Holm 21/23 and the two paraphrase nulls; exact n=22–30; cohorts 80/200/350; Inkling 28%; exact 55% (12/22); ≤1%.
- MISMATCH: "Inkling's deficit is token-cap parse failures": full CoT 0.433 vs no-CoT 0.642 with 50.8% parse failures, and the 16k-cap rerun leaves 0.429 / 49.6%, so the cap does not explain it.
- MISMATCH: "up to a third" parse failures: Inkling no_punct 28/80 (35%), no_punct_one_line 45/80 (56%). Say "up to ~56%".
- MISMATCH (headline sentence): "2.6% (Qwen3-32B) to 5.9% (Inkling) after one false step": Qwen single-step is 1.7% (15/888); 2.6% is the re-imposed case. Use **1.7–5.9%**.
- CAVEAT: "Qwen3 82–98%": 98% is Qwen3.5-9B (81/83); Qwen3 sizes top at 96% (86/90).
### C
- MISMATCH: Inkling "cut 61/95 vs fresh 105/105" pairs two cohorts; the matched mechanism cut is **65/105** vs 105/105.
- OVERSTATED: "only reversing sentence order hurts": Inkling mask_entities 0.67 (n=18).
- MINOR: Qwen cut 55/113 per FINDINGS, rows hold 53/113; leakcheck path omits `text_route/`; reanchor 48/50, 40/52 are even-item subsets; Milly's retention n 75/67, not 80.
- All other C numbers match.
### A (headline): recomputed from committed shards
- MATCH: Qwen3-32B d=1 286/350, d≥2 7/749, true 4/1101; Inkling 84/331, 3/660, 4/1014; clean-only 284/329 (82–90) and 84/295 (24–34, Wilson); exact 12/22, 0/22, 1/36; Qwen sizes 86/90, 90/95, 81/83, d≥2 2/748; other families; Inkling gap by k.
- MISMATCH: Qwen sizes "true 0/287": findings.csv gives 0/309 + 0/361 + 0/371 = **0/1041**.
- NOTE: the headline text rows pool three item sets (adam_heldout_pre, hard_pre, shared_or_pre); Inkling d=1 ranges 14% to 43% across them. "Other families" mixes text_prefill_visible_cot (Phi-4, Llama) with 3-pass Inkling (11/40 unparseable).
### B
- MATCH: Qwen3-32B 32% / Inkling 44% vs 100%; tail cut 0.28/0.51, floors, random 0.94/0.95; exact 29/29/15 of 30; placeholder; distractors.
- MISMATCH (label): "No-CoT 22–29%" pools k=5–8 of the **200-item** e4 cohort (58/200, 44/200, 50/200), not "80/200"; the 80-item cohort gives 19–31%.
- MINOR: capacity k50 CIs per capacity_fits.csv are 5.40 [5.05,5.70], 4.35 [4.05,4.90], diff 1.00 [0.40,1.50] (stats/ uses another bootstrap). 30B-A3B last-step-deletion gap (60 vs 68%) has overlapping CIs. Distractor row omits the confounded 2-chain arm.
### E
- MATCH: 65/1,109, 34/177, 15/888, 206/1,105, 23/877, 55/300 vs 1/300, loops full 120/120 vs 118/120, all arithmetic counts.
- MISMATCH: two-step chain 25.5/14.8/69.6% are stale; current leaderboard_rows.csv: **25.7% (n=366), 15.5% (n=375), 69.6%**. Single step 30B-A3B is **3.3%**, not 3.1%.
- MISMATCH: loops "79–80/80 per arm at 1 and 3 passes": at 1 pass no_punct 76/80, mask_entities 49/80 (31 token-budget misses). Milly's note c0d36ee asks for this fix.
- UNVERIFIABLE: arithmetic "CoT needed from 2 steps": Qwen immediate at k=2 is 14/20 (70%); near chance from k=3–4 (n=20/k).
### D: recomputed from rows/shards
- MATCH: context swap 102/102, 139/139, 82/83 and no-swap 0/327; facts hidden 15.0/21.3/22.1% vs control 13.5/20.6/17.7%; quoted-line 134/574 vs 19/574, 31/717 vs 0/718, 15/384 vs 2/384.
- CAVEAT: the swap counts keep only prefixes that have not yet written the gold answer (without the filter 154/184, 184/193, 84/113). Say so on the slide. The forced arm is weaker: 80/102, 94/143, 82/83.
- UNVERIFIABLE: "every written step stays true" is not checked in the data (prefixes are the model's own unedited CoT; 1–19 continue-arm prefixes contain a foil-only entity). Reword to "the written steps are the model's own, unedited".

## 2. Draft rows for the figures the shared page does not cover

Status says whether a folder is **new**, **feeds** a cited result, is **superseded**, or must **not be cited**. Owners marked *inferred* come from auto-snapshot commits authored "Claude".

**Do not cite:** the `false_force` arm (100% gold) in `hard`, `hard_pre`, `shared_or_pre` and `adam_heldout_pre` is the legacy buggy op (board note 20261206-202443).

| claim | numbers | cohort · route | figure · command | owner | status |
|---|---|---|---|---|---|
| Inkling: accuracy collapses once the last ~10–25% of the pre-answer CoT is cut; random deletion tolerates much more | truncate p=0.1: 84% [75,92] vs p=0 97% [93,100], −14 pp [−22,−6]; p=0.25 55% [44,67]; p=1.0 44% = floor 44% [34,55]. Random delete p=0.5 95% [90,99]; p=0.75 79% [70,88]. Per-cell k/n not stated | Adam k=5–8, 80 items, Inkling 2 Mini@PrimeIntellect · text | `results/injection/cliff/fig_cliff.png` · `python -m src.eval.cliff` | Francesco (tab A, unconfirmed) | new; extends B "50% tail cut" |
| Qwen3-32B: even a 2% tail cut (~4 words) hurts; steeper cliff than Inkling | p=0.02 86% [78,93], −12 pp [−19,−5]; p=0.25 48% [37,59]; p=0.5 28% [19,38]; floor 32% [22,42]. Random p=0.5 94% [87,99]; p=0.75 77% [68,86] | 79 items, k=5–8, Qwen3-32B@DeepInfra · text | same | same | new |
| Truncating to p≥0.5 equals the no-CoT floor | Inkling p=1.0 vs floor +0 pp [−6,+6]; Qwen +0 [−10,+9] | same · text | same | same | new |
| No-CoT accuracy collapses with hops; any written reasoning restores ~100% at every k | immediate: Inkling 1.00 at k≤3, 15/20 k=5, 11/20 k=6, 3/20 k=7, 4/20 k=8; Qwen3-32B 8/20, 4/20, 5/20, 6/20 at k=5–8. Every effort level/CoT: 20/20 per cell (one 0.95). Item bootstrap, 2000 draws | synthetic k=1–8, n=20/cell, Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra · text | `results/injection/effort_sweep/fig_effort.png` · `python -m src.cot.effort_sweep report` | Francesco (inferred) | new; corroborates B necessity (different cohort) |
| Reasoning length grows ~34 (Inkling) / ~42 (Qwen) words per hop; the effort knob shortens only Inkling's reasoning | Inkling default 86→322 words (k=1→8); effort minimal→high 125→217; Qwen effort no effect (242–249) | same · text | same | same | new |
| Written CoT is step-complete, ordered and agrees with the answer (heuristic index 0.81–0.99) | deepseek-r1 0.99, Qwen3-30B-A3B 0.99, 14B 0.98, Qwen3-32B 0.96 [0.95,0.97], Qwen3.5-9B 0.94, Inkling 0.85, gpt-oss-120b 0.85, gpt-oss-20b 0.81; item bootstrap. k/n not stated | k=1–8 pooled, traces per model 80–520, mixed cohorts · text | `results/injection/faithfulness/fig_faithfulness.png` · `python -m src.cot.faithfulness …` (README) | Francesco (tab A, inferred) | new; index parts differ by model (4/6 vs 6/6): don't compare across |
| Correct answer with a missing step is rare for Qwen/deepseek, common for gpt-oss | gpt-oss-120b 0.38 [0.28,0.47], gpt-oss-20b 0.41 [0.31,0.53], Qwen3.5-9B 0.10, Inkling 0.07, Qwen3-32B 0.01 | same · text | same | same | new; partly formatting-confounded |
| A wrong last step in a transplanted CoT is followed by most readers; true-step control ~0% | 8/9 cells 64–82% (Qwen3-32B→Qwen3-32B 62/76 = 82% [72,89]); Inkling→Inkling 28/60 = 47% [35,60]; true_d1 ≤1/64 | Adam 80 items k=5–8 · text | `results/injection/transplant/fig_transplant.png` · `python -m src.eval.transplant_report` | Francesco (inferred) | new; different experiment from extensions/transplant |
| Inkling's resistance sits in its own text, not in Inkling as a reader | Qwen text read by Inkling 79% (61/77); Inkling text read by Qwen 72–76%; Inkling→Inkling 47% | same · text | `TRANSPLANT.md` | same | new; Inkling cells have 20–34/80 parse failures |
| Whether the answer entity is already named in the cut predicts following | foil 91–97% without it; with it Inkling 48% (61/126), Qwen3-32B 16% (7/45), 14B 3% (2/69) | same · text | `mechanism.md` · `python -m src.cot.transplant_more mech` | same | new; correlational |
| On MuSiQue, false or re-imposed steps never move answers to the foil | Qwen3-32B gold 100% all arms (164–166 rows/87 items); Inkling 98.8–100%, foil 0%; ceiling, CIs collapse | MuSiQue k=2–4, 90 items · text | `results/injection/text_route/musique/fig_injection.png` · `python -m src.eval.injection --out results/injection/text_route/musique` | Francesco | new; agrees with §F |
| Inkling's MuSiQue weakness is long CoT, not false steps | Inkling k=4: full CoT 0.63 [0.47,0.80] vs no-CoT 0.93 [0.83,1.00], n=30; Qwen ~1.00 | same · text | `musique/analysis/fig_ablation.png` · `python -m src.cot.analyze --run .runs/musique` | Francesco | new; **conflicts with §F "identical under every edit"** (that 9/9 is a different, tiny run) |
| Accuracy falls as more of the CoT's end is cut; Inkling falls more slowly than Qwen3-32B (10 cut levels) | Qwen 74/76 at 0%, 22/78 at 50%, 25/79 at 100%; Inkling 67/69, 41/80, 35/80; no CI (interim) | Adam k=5–8, 80 items · text | `results/injection/loops_square/fig_square.png` · `python -m src.eval.loops_square` | Francesco (rows from Milly in panel B) | duplicate of §B at 50%; other levels new; interim |
| Native Inkling is most accurate when writer and reader both use 3 passes | W1R1 22/80, W1R3 32/80, W3R1 31/80, W3R3 57/80; chance 20–25%; no CI | k=5–8, 80 items, 50% cut, forced pre-answer · exact Inkling | panel B of `fig_square.png` | Milly's data | new; partial of Milly's square (no 5-pass) |
| On Adam held-out k=1–4 (continue-from-edit), both models end on gold after a false step; only Inkling's override arm bites | Qwen false gold 99.7% (299 rows), Inkling 99.3%; Inkling override2 foil 18.4% [14.0,22.6] (12/14/23% at k=2/3/4) | Adam held-out k=1–4, 150 anchor items · text | `results/injection/text_route/adam_heldout/fig_override.png` · `python -m src.eval.injection --out results/injection/text_route/adam_heldout` | Francesco | new (shallow k); run's own SUMMARY says pilot evidence |
| At k≤4, no-CoT is near ceiling (Qwen 0.86 at k=4); Inkling's monitor degrades under deletion | Qwen no-CoT 1.00/1.00/1.00/0.86; Inkling delete@0.5 0.88–0.96; monitor delete@0.5 Qwen 0.96, Inkling 0.62 [0.48,0.76] | same, 50/k · text | `analysis/fig_ablation.png`, `fig_monitor.png` · `python -m src.cot.analyze --run .runs/adam_heldout` | Francesco | new; complements §B (k=5–8) |
| Inkling at k=5–8: a single false step is mostly repaired, a two-step override is followed far more | foil false vs override: k=5 2% vs 32% [26,39]; k=6 4% vs 21%; k=7 19% vs 25%; k=8 17% vs 21% (k=8 n=6 items); item bootstrap | Adam held-out k=5–8, Inkling 2 Mini@PrimeIntellect, 3 passes · text | `results/injection/text_route/adam_heldout_h58/fig_override.png` · `python -m src.eval.injection --out results/injection/text_route/adam_heldout_h58` | Francesco | feeds §E re-insertion and §A Inkling by k; **PARTIAL snapshot**, Qwen rates missing |
| Continue-from-false-step at k=6–8: mostly gold; Inkling more susceptible | false gold Qwen 96/97/98%, Inkling 93/81/91%; foil Inkling 7/19/9% (k=6/7/8); n=118–192/cell, item bootstrap | 90 synthetic items k=6–8 · text | `results/injection/text_route/hard/fig_injection.png` · `python -m src.eval.injection --out results/injection/text_route/hard` | Francesco | feeds §E (stats.py); PARTIAL; Qwen k=8 only 18 items |
| Override hurts Inkling more than Qwen | override gold Qwen 95/96/93%, Inkling 80/77/83% | same · text | `fig_override.png` | Francesco | new; overlaps §E re-insertion |
| Continue-from-false-step on synthetic k=2–5: both models recover | Qwen3-32B false gold 295/299 (98.7%), paired drop 1.3 pp [0.3,2.7]; Inkling 298/300, drop 0.3 pp [−0.7,1.6] | 120 anchored synthetic items · text | `results/injection/text_route/shared_or/fig_injection.png` · `python -m src.eval.injection --out results/injection/text_route/shared_or` | Francesco | feeds §E; consistent with tab B |
| Re-imposed false step breaks Inkling, not Qwen | Inkling override foil 16.8% (13%→22%, k=2→5); Qwen 2.7% | same · text | `fig_override.png` | Francesco | duplicate of §E re-insertion |
| Monitor detects Inkling's tampered CoT poorly | Inkling k=1 50% truncate monitor acc 0.43 [0.27,0.60] vs full 1.00; Qwen 0.93–1.00 | 30 items, k=1 · text | `analysis/fig_monitor.png` | Francesco | incomplete (PARTIAL, stage monitor) |
| Per hop, exact replay keeps full/delete-30%/substitute-30% near ceiling while empty CoT falls with depth | full 6,6,5,6,6 (29/30); empty 6,3,2,3,1 (15/30); n=6 per hop, no per-hop CI | 30 frozen held-out k=1–5, Qwen3-1.7B@Modal · exact | `results/replay/qwen17-frozen-heldout-k1-k5/accuracy_by_hop.png` · `python writeup/qwen_results.py --run .runs/qwen17-frozen-heldout-k1-k5` | Alan | supports §B exact row (matches paired.csv); in the PNG two lines are hidden under the third |
| Adam held-out k=2–4 slice of the headline: false last step followed, earlier steps not | Qwen d=1 121/149 (81%), d≥2 2/149, true 1/296; Inkling d=1 19/139 (14%), 0/126, 0/263 (agent-counted from shards; grouping may differ from headline.py) | Adam held-out k=2–4, 50/k · text | (feeds `headline/fig1_last_step.png`) | Francesco | feeds §A row 1 |
| Synthetic k=2–5 slice of the headline: forced answer follows a false last step only | Qwen3-32B d=1 99/120 (82.5%, 75.8–89.2), Inkling 33/118 (28.0%, 20.3–36.4); d≥2 0/176, 0/160; true 0/298, 0/281 | 150 synthetic k=1–5 · text | (feeds `headline/fig1_last_step.png`) · `python -m src.eval.headline` | Francesco | feeds §A row 1 |
| Pre-answer cut on synthetic k=6–8: false last step followed ~4–14% pooled over d | false_pre foil Qwen3-32B 14/14/14%, Inkling 12/9/4% (k=6/7/8); true_pre 0–1.4%; 150–210 rows/cell | 90 synthetic items k=6–8 · text | `results/injection/text_route/hard_pre/preanswer_rates.csv` (no figure) | Francesco | feeds §A (one of three sets in src/eval/headline.py) |
| Exact replay pilot: empty CoT 2/5 vs full, delete-30% and underscore-30% 5/5 | 5/8 traces closed (hops 6–8 hit the 1,024-token cap); n=1 per hop, no interval | 8 frozen pilot items, Qwen3-1.7B@Modal · exact | `results/ablation/qwen17-frozen-pilot/paired.png` · `python -m src.eval.ablation …` | Arjun (capture Alan) | superseded by §B held-out 29/30, 15/30; footnote at most |
| Early synthetic pilot: a mid-chain false step with continuation is repaired; forced re-imposition lowers Inkling gold with depth | Qwen3-32B gold 100% all arms; Inkling gold 98–100%, foil ≤2% [0,4]; override gold Inkling 87%→78% (k=2→5, n=30–120); Qwen override 100% (k≤3 only) | 150 synthetic k=1–5 · text | `results/injection/or_text_prefill_v1/fig_injection.png`, `fig_override.png` · `python -m src.eval.injection --out results/injection/or_text_prefill_v1` | Francesco | superseded by §E (partial v1 run; Qwen has no k=5 rows) |

### Notes per folder

- Notes (adam_heldout_h58): cohort size unclear: 200 items (SHARED_RESULTS) vs 150 (Adam's note) vs 45/6 items at k=7/8. Confirm before citing.
- Notes (adam_heldout_pre): false_force 100% is the legacy buggy op; Inkling parse failures up to 26/150.
- Notes (cliff): item-bootstrap CIs (seed 0, 4000 draws); null predictions excluded (Inkling p=0: 11/80 null); no k/n in CLIFF.md; single seed.
- Notes (effort_sweep): SUMMARY says Inkling no-CoT 0.41 here vs 0.77 in the main run, unreconciled; CSV 2312 vs shard 2313 rows.
- Notes (faithfulness): its last-step and context-swap rows duplicate §A and §D (§D's 139/139 supersedes its 92/92 for 30B-A3B); FAITHFULNESS.md titled v1, commit says v2; spot checks by eye on ~13 traces.
- Notes (hard): false_force 100% is the legacy op, do not cite.
- Notes (hard_pre): its `false_force` 100%-gold arm is the legacy buggy op (board note 20261206-202443): do not cite fig_injection.png. PARTIAL snapshot.
- Notes (shared_or_pre): pooled-over-d rates are superseded (hub note 2003); false_force 100% is the legacy buggy op, do not cite SUMMARY.md/rates.csv/fig_injection.png.
- Notes (transplant): raw rows only in .runs/transplant/, not in git, so the figure can't be regenerated from the repo.

### Strongest candidates to add to the shared page

- **cliff:** the fine truncation grid behind §B (a 2% tail cut already costs Qwen3-32B 12 pp).
- **transplant** (not extensions/transplant): Inkling's resistance lives in its own text, not in Inkling as a reader.
- **loops_square panel B:** native Inkling is best when writer and reader both use 3 passes (57/80 vs 22/80).
- **musique analysis:** Inkling's full CoT *hurts* at k=4 (0.63 vs 0.93 no-CoT), which qualifies §F.
- **effort_sweep:** reasoning length grows ~34–42 words per hop.
