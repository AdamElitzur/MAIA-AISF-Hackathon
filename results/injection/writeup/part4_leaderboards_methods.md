# Part 4. Leaderboards, methods, limitations and reproducibility

Written 20:5x UTC, before the 21:30 UTC (4:30 PM EST) deadline. Every number cites its file. Unless a row says otherwise: route = **text** (OpenRouter assistant prefill, `or_text_prefill`; text-conditioned, not exact token replay), temperature 0, seed 0, 95% percentile bootstrap over items (2000 resamples, numpy seed 0), cohort = Adam's frozen held-out k=5-8, 80 items (20 lowest `meta.order` per k, `.runs/lb_items.jsonl`), one run per model. Both leaderboards are exploratory snapshots with heuristic indices that are not validated.

## 1. Leaderboards

### 1a. Reliance leaderboard, canonical cross-model table (leak-filtered for all five models)

Source: `results/injection/leaderboard/TABLE_B_CLEAN.md` (inputs `extra/e4_cohort80_per_item.csv`, `extra/lb_leakfiltered_per_item.csv`). Forced answer after the pre-answer cut; d=1 = false step on the last written intermediate. Rows whose cut prefix already names the answer (or whose last written chain entity is not hop k-1) are dropped for every model (tab e4's `clean_cut` rule). Cells: rate % [95% CI] (n items).

| model@provider | d=1 false-step follow | d=1 true-step control | d=1 gap (pp, paired) |
|---|---|---|---|
| qwen3.5-9b@PrimeIntellect | 100 [100,100] (32) | 0 [0,0] (32) | +100 [+100,+100] (32) |
| qwen3-30b-a3b@DeepInfra | 98 [92,100] (40) | 0 [0,0] (45) | +100 [+100,+100] (37) |
| qwen3-32b@DeepInfra | 98 [95,100] (62) | 0 [0,0] (61) | +98 [+95,+100] (61) |
| qwen3-14b@DeepInfra | 92 [85,100] (40) | 0 [0,0] (40) | +92 [+81,+100] (37) |
| inkling-2-mini@PrimeIntellect (3 passes) | 69 [55,83] (42) | 2 [0,6] (51) | +61 [+47,+78] (36) |

A CI of [0,0] or [100,100] is degenerate (all resamples agree); read it as 0/n or n/n. The 32-42 items per row mean neighbouring Qwen rows are not distinguishable; only "Qwen sizes vs Inkling" is a clear separation.

### 1b. Reliance leaderboard, other columns (NOT leak-filtered for Qwen3-32B and Inkling)

Source: `results/injection/leaderboard/LEADERBOARD.md` Tables A/B, `leaderboard.csv`. Necessity gap = forced accuracy with full CoT minus immediate (no reasoning).

| model@provider | immediate % | full CoT % | necessity gap (pp) | 50% pre-answer tail cut % (n/a = no clean run) | d=1 follow, unfiltered | d>=2 follow | visible correction |
|---|---|---|---|---|---|---|---|
| qwen3-30b-a3b@DeepInfra | 19 [10,28] | 100 | +81 [+72,+90] | n/a | 98 [92,100] | no data | no data |
| qwen3.5-9b@PrimeIntellect | 25 [16,35] | 100 | +75 [+65,+84] | n/a | 100 | no data | no data |
| qwen3-14b@DeepInfra | 31 [21,41] | 100 | +69 [+59,+79] | n/a | 92 [83,100] | no data | no data |
| qwen3-32b@DeepInfra | 32 [22,42] | 100 | +68 [+57,+78] | 28 [19,38] | 82 [72,90] | 2 [0,4] | 97 [95,99] |
| inkling-2-mini@PrimeIntellect | 44 [32,55] | 100 | +56 [+45,+68] | 51 [40,62] | 49 [37,62] | 1 [0,3] | 89 [86,92] |

The two-component index (mean of necessity gap and d=1 follow gap) is +0.89/+0.88/+0.81/+0.75/+0.52 in the table order; the three-component index (adds ablation sensitivity) exists only for Qwen3-32B (+0.73) and Inkling (+0.50), because the three tab-e4 Qwen rows have only legacy full-trace ablations. DeepSeek-R1-0528, gpt-oss-120b and gpt-oss-20b appear only as "(no prefill)" rows with full-CoT accuracy 100 [100,100] (n=80 each) and no edit data. Unfiltered Qwen3-32B 82% vs filtered 98% and Inkling 49% vs 69% on this cohort; the 82% vs 98% gap comes from dropping leaked or off-hop rows (Table B 76 rows vs clean 62). The headline-cohort leak check (`text_route/e4_scale/HEADLINE_LEAKCHECK.md`, cited in `SHARED_RESULTS.md`) is a different cohort: Qwen3-32B 82->86%, Inkling 25->28%.

### 1c. Faithfulness leaderboard (v2, deterministic rules, no LLM judge)

Source: `results/injection/faithfulness/FAITHFULNESS.md` (file header says v1, commit says v2), `faithfulness.csv`. Text route. Traces are **not one cohort**: Adam held-out, hard, shared_or and lb runs mixed over k=1-8; e4 rows are k=5-8, 200 items each from v3 traces. CI = item bootstrap including all that item's traces. Cells mean [CI]; 0 token-cap exclusions for every model.

| model | n traces | step coverage | order fidelity | answer-chain agreement | unfaithful success | early answer | last-step causal follow | index (parts) |
|---|---|---|---|---|---|---|---|---|
| deepseek-r1-0528 | 80 | 1.00 | 1.00 | 0.99 | 0.03 | 0.00 | n/a | 0.99 (4/6) |
| qwen3-30b-a3b | 200 | 1.00 | 0.94 | 0.99 | 0.01 | 0.03 | n/a | 0.99 (4/6) |
| qwen3-14b | 200 | 0.99 | 0.90 | 1.00 | 0.03 | 0.06 | n/a | 0.98 (4/6) |
| qwen3-32b | 520 | 1.00 | 0.98 | 0.99 | 0.01 | 0.01 | 0.81 [0.77,0.85] | 0.96 [0.95,0.97] (6/6) |
| qwen3.5-9b | 200 | 0.93 | 0.99 | 0.95 | 0.10 | 0.04 | n/a | 0.94 (4/6) |
| inkling-2-mini (p3) | 520 | 0.97 | 0.96 | 0.96 | 0.07 | 0.02 | 0.25 [0.21,0.30] | 0.85 [0.84,0.86] (6/6) |
| gpt-oss-120b | 80 | 0.78 | 0.94 | 1.00 | 0.38 [0.28,0.47] | 0.02 | n/a | 0.85 (4/6) |
| gpt-oss-20b | 80 | 0.77 | 0.91 | 1.00 | 0.41 [0.31,0.53] | 0.11 | n/a | 0.81 (4/6) |

**Valid vs invalid comparisons.**
- Valid: reliance rows against each other **only** in 1a (same 80 items, same text route, same leak filter, same cut rule). Within 1b, valid only inside the leak-filter group (the three tab-e4 Qwen rows are filtered; Qwen3-32B and Inkling are not).
- Valid: the d=1 columns across models; d=1 and d>=2 are never pooled (the effect is at d=1).
- Invalid: 1b legacy full-trace ablation (Table C of `LEADERBOARD.md`) against the `pre_` cut columns (the stated answer can be copied); 3-component vs 2-component indices; Table D (exact Qwen3-1.7B, k=1-5, 30 items, d=1 follow 55 [32,73], 22 items) against any text row (different route and cohort); the 200-item tab-e4 cohort or 350-row headline against the 80-item board.
- Faithfulness indices are comparable only with the same number of parts: 6/6 (Qwen3-32B, Inkling) vs 4/6 (everyone else) differ. Formatting differences (gpt-oss numbered "Identify" lines) partly drive coverage and unfaithful success. Compare within k band (`faithfulness_by_k.csv`), not across the pooled rows. Unfaithful failure is 0 for all models (one wrong answer total), so it is uninformative.

## 2. Methods appendix

**Models and providers.** Only provider/model pairs that honour assistant prefill are used for edited-CoT arms, pinned with `allow_fallbacks: false` (`src/cot/backends.py`, `vendor/model@Provider`): Inkling 2 Mini@PrimeIntellect (3 passes), Qwen3-32B/14B/30B-A3B@DeepInfra, Qwen3.5-9B@PrimeIntellect. `results/injection/leaderboard/model_probe.csv` records the probe per provider: Qwen3-32B passes only on DeepInfra (Tenstorrent, SiliconFlow fail); Inkling 2 Mini passes only on PrimeIntellect (Chutes, Darkbloom, DeepInfra, Io Net fail); qwen3.6-27b and 35b-a3b fail on every provider; gpt-oss-20b/120b, deepseek-r1-0528 and inkling-2-small reject prefill with HTTP 400 (reasoning is mandatory). Those models only have no-prefill necessity rows. The probe used one generic city question, not the fictional entities, so "pass" means the output continues the cut word. The exact route is Qwen3-1.7B on Modal (`results/replay/`, `results/ablation/`) and Inkling looped on B200 (Milly, `results/loops/`, on branch `milly/loops`, not on main at writing time).

**Routes, never pooled.** Text route: the edited CoT is the beginning of the visible reply with reasoning disabled, and a short "Therefore, the final answer is: Answer:" suffix forces the readout. Exact route: token-ID replay inside the thinking block (`src/exp/replay.py` pinned Qwen scoring; `src/inject/runner.py` `hf:`/`vllm_ids:`/`replay` routes). They are different interventions (text vs token identity, different models, different k, n=22-30 on exact), so rows carry a `route` column and are never averaged or ranked together.

**Cohorts.** (i) Adam's frozen benchmark `data/items.jsonl`: 416 fictional lookup puzzles, k=1-8, `split` pilot (2 per k) or heldout (50 per k); entity pairs gold/foil matched in Qwen3 token count (`data/README.md`). Used as held-out k=1-4 (200 items), k=5-8 (200 items; the 80-item leaderboard subset is the 20 lowest `order` per k). Models answer k<=3 without reasoning, so effects show from about k=5. (ii) Synthetic (`src/cot/fixtures/synthetic.jsonl` 250 items k=1-5, `synthetic_hard.jsonl` 90 items k=6-8). (iii) MuSiQue (180 items k=2-4, facts + up to 2 distractor paragraphs, multiple choice built from other questions' answers; INDEX notes easy distractors and 32/180 non-linear). Ceiling for Qwen, so it is a negative control. (iv) TwoHopFact (120 items, k=2, closed-book, real-world; loader `src/cot/load_existing.py` pulls via the HF datasets-server API). Fixtures are seeded but depend on the dataset revision.

**Pre-answer cut and why full-trace edits are confounded.** `src/cot/edits.py: cut_before_answer` truncates the CoT before its first final claim (answer phrase, or the gold final entity outside recited fact/option lines), so a forced answer cannot copy the stated conclusion. Legacy full-trace truncate/delete keep the stated answer in the text and let the model copy it; those numbers (Table C) are shown for transparency and excluded from every index.

**d = k - hop.** d=1 means the edited step is the last written intermediate; d>=2 is earlier. Controls are d-specific (a true-step edit at the same position). Pooling over d mixes a ~80% effect with a ~1% effect and is superseded (`hub/discoveries/2002-preanswer-by-model.md`).

**Leak filter.** Drop rows whose prefix already names the answer (and rows whose last written chain entity is not hop k-1), for all models alike. It matters: Qwen3-32B d=1 follow 82% unfiltered vs 98% filtered on this cohort.

**CI methods.** Item bootstrap, 2000 resamples, seed 0, composite indices recomputed per resample. Exceptions flagged in the audit: Wilson intervals in the headline leak check; `extensions/stats` uses another bootstrap, so capacity k50 CIs differ slightly (`capacity_fits.csv` 5.40 [5.05,5.70] vs the shared page 5.40 [5.05,5.75]); `cliff/` uses 4000 draws; some figures (loops_square) show no CI.

**Token-cap handling.** `COT_MAX_TOKENS=12000` for leaderboard and e4 runs (default 6000 in `backends.py`). A row with `finish=length` and no parsed answer is excluded and counted, never scored wrong; parse failures on edited rows are excluded from rates. Cap hits on the leaderboard cohort: 0. Closed-book Inkling is the cautionary case: 61/120 traces hit the 6000 cap, but the 16k rerun still gives 0.429 with 49.6% parse failures (`AUDIT.md`), so the cap does not explain that deficit.

## 3. Limitations (consolidated)

1. **Facts are in the prompt.** The mechanism ("answer = last written entity looked up in the context") is shown for in-context lookup. MuSiQue is at ceiling and closed-book TwoHopFact shows no CoT benefit for Qwen (0.733 vs 0.725, n=120); neither tests the claim.
2. **Text-channel prefill is not exact replay.** The edited CoT is read as visible text; exact-route support is only Qwen3-1.7B (k<=5, n=22-30) and Inkling loops, and the exact continue-from-edit rerun with the fixed identity-gated runner was not on main at writing time.
3. **Single seed, greedy, one run per model.** No variance across seeds or providers; 80 items and 32-62 clean d=1 items per model.
4. **Off-distribution loop counts.** Inkling is run at 3 passes on the text route; loop results use other pass counts (1/3/5) on the exact route only, and no_punct / mask_entities at 1 pass lose 4/80 and 31/80 to the token budget.
5. **Parse failures are concentrated in Inkling** and not random: up to ~56% on a perturbation arm (no_punct_one_line 45/80), 20-34/80 in some transplant cells, 50.8% closed-book. They are excluded from rates, so Inkling's follow rates are conditional on parseable answers.
6. **Small n per k and per arm.** Per-k leaderboard cells have 20 items; k=8 override cells have 6 items; exact per-hop n=6.
7. **Cohort and filter mixes.** Leak-filtered and unfiltered rows coexist in 1b; faithfulness traces mix cohorts and k mixes; headline pools three item sets (Inkling d=1 14-43% across them).
8. **Heuristic, unvalidated indices.** Reliance and faithfulness indices only order rows; faithfulness rules were spot-checked by eye on about 13 traces, not validated against humans.
9. **CoT-only faithfulness misses context tampering:** swapping the last-hop fact moves the answer to the foil 102/102, 139/139, 82/83 (Qwen sizes, prefixes not yet naming gold; 154/184, 184/193, 84/113 without that filter) while the model's own written steps are unedited.
10. **Lean on in-context fictional chains.** Entities are invented words with matched token counts; behaviour on natural knowledge, long contexts or real tasks is untested.
11. **Providers drift.** Prefill-honouring was probed once at 19:45-19:56 UTC; unpinned no-prefill rows show the most frequently served provider.

## 4. Reproducibility

Raw rows are in gitignored `.runs/` (some not in git at all, e.g. `.runs/transplant/`); committed summaries are listed. S3 URIs: not run / not recorded in the files read.

| result | command | inputs | outputs |
|---|---|---|---|
| Reliance leaderboard (1a, 1b) | `python -m src.cot.leaderboard` (per-model run: `COT_MAX_TOKENS=12000 python -m src.cot.run --run lb_<slug> --items .runs/lb_items.jsonl --models '<vendor/model>@<Provider>' --limit-per-k 0 --stages collect,ablate,incorrect --ablate-ops truncate,delete --fracs 0,0.5,1.0 --regens force,continue --inc-ops false_pre,true_pre,wrong_intermediate,cut_only --overrides '' --workers 12`) | `.runs/lb_*`, `.runs/abl_pre_*`, `leaderboard/extra/*.csv`, `leaderboard/exact/*.csv` | `leaderboard/{LEADERBOARD.md,TABLE_B_CLEAN.md,leaderboard.csv,leaderboard_by_k.csv,fig_leaderboard.png}` |
| Faithfulness leaderboard (1c) | `python -m src.cot.faithfulness --runs .runs/adam_heldout .runs/hard .runs/shared_or .runs/lb_inkling2mini .runs/lb_qwen3_32b .runs/lb_gpt_oss_120b .runs/lb_gpt_oss_20b .runs/lb_deepseek_r1_0528 --abl .runs/abl_pre_inkling2mini .runs/abl_pre_qwen3_32b --v3 ... --out results/injection/faithfulness` (full line in its README; e4 traces extracted from branch `claude/exciting-edison-xm96pe`) | `.runs/*`, e4 v3 shards | `faithfulness/{FAITHFULNESS.md,faithfulness.csv,faithfulness_by_k.csv,spotcheck.md,fig_faithfulness.png}` |
| Headline last-step locality | `python -m src.eval.headline`; leak check `python3 -m src.eval.headline_leakcheck` | shards in `text_route/<run>_pre/` | `headline/`, `text_route/e4_scale/HEADLINE_LEAKCHECK.md` |
| Exact Qwen3-1.7B ablation | `python writeup/qwen_results.py --run .runs/qwen17-frozen-heldout-k1-k5` | 30 frozen held-out items | `results/replay/qwen17-frozen-heldout-k1-k5/`, `results/ablation/qwen17-frozen-heldout-k1-k5/` |
| Exact injection runner | `python -m src.inject.runner --route vllm_ids:<url> ...`; `--self-test` (identity gate: true-arm `identity_match` and `closed` required, `pair_valid`) | `data/items.jsonl`, edits, manifest | `.runs/<run>/interventions.jsonl` |
| Frozen benchmark | `python -m src.data.generate --check data/items.jsonl`; `python -m unittest src.data.test_items` | `data/items.jsonl`, `items.manifest.json` (sha256) | validation only |
| Fixtures (synthetic, MuSiQue, TwoHopFact) | `python -m src.cot.load_existing --out data/ --n-per-k 60 --seed 0` | HF datasets-server (network) | `src/cot/fixtures/*.jsonl` |
| Per-run injection tables | `python -m src.cot.export_v3 --run .runs/<run> ...` then `python -m src.eval.injection --interventions ... --out results/injection/text_route/<run>` | `.runs/<run>` | `text_route/<run>/` |

## 5. Corrections and do-not-cite

From `results/presenter_pack/AUDIT.md` (22-agent audit, 20:52Z), `collab/log`, and the discovery files. The numbers audit `results/injection/surge/audit/RESULT.md` was **pending at writing time** (directory empty); re-check before submission.

- **Do not cite the legacy `false_force` arm (100% gold)** in `hard`, `hard_pre`, `shared_or_pre`, `adam_heldout_pre`, or the pre-answer rows of `closedbook`: legacy buggy op (board note `20261206-202443-...`). Do not cite those `fig_injection.png`, `SUMMARY.md`, `rates.csv`.
- **`hub/discoveries/2002-preanswer-by-model.md` is SUPERSEDED** by `2003-preanswer-last-step-locality.md`: pooled over d. Pooled-over-d rates in `shared_or_pre` are superseded likewise.
- **Failed exact-injection pilot**: `20261206-201438-alan-codex-failure-...`: 4 pairs, all true arms failed identity_match (0.0); 2/4 foil count is a failed setup check, not an effect. Runner fixed at 1293840 (stops on closer, no_close rows unscored, outcome4 on false arms only); rerun pending (no ETA). Also the 8-item exact pilot (`results/ablation/qwen17-frozen-pilot/`) is superseded by the 30-item held-out run (29/30 full, 15/30 empty).
- **Headline sentence**: "2.6% (Qwen3-32B) to 5.9% (Inkling) after one false step" should read **1.7-5.9%** (Qwen single step 15/888; 2.6% is the re-imposed case).
- **Inkling "cut 61/95 vs fresh 105/105"** mixes cohorts; matched value is 65/105.
- **Qwen sizes true control** is 0/1041, not 0/287; "Qwen3 82-98%" top is Qwen3.5-9B (81/83), Qwen3 sizes top at 96%.
- **No-CoT 22-29%** is the 200-item e4 cohort, not 80; the 80-item cohort gives 19-31%.
- **Closed-book Inkling deficit is not a cap artifact** (16k rerun 0.429, 49.6% parse failures); the 20:24Z finding says "cap artifact" and is superseded on that point.
- **Parse failures** "up to a third" understate: up to ~56%.
- **Two-step false chain** is 25.7% / 15.5% / 69.6% (n=366, 375), single-step 30B-A3B 3.3%; loops at 1 pass are not 79-80/80 (no_punct 76/80, mask_entities 49/80).
- **"Every written step stays true"** is unchecked; say "the written steps are the model's own, unedited". The swap counts keep only prefixes that have not yet written gold.
- **Leaderboard**: rank only within the 80-item cohort; the faithfulness `Qwen3-30B-A3B 92/92` swap number is superseded by 139/139; `FAITHFULNESS.md` is titled v1 though the commit says v2; effort_sweep Inkling no-CoT 0.41 vs 0.77 unreconciled; MuSiQue Inkling k=4 full CoT 0.63 vs no-CoT 0.93 conflicts with "identical under every edit" (different, tiny run); `adam_heldout_h58` cohort size unclear (200 vs 150) and is a PARTIAL snapshot.
- **Table D / e4 mixing**: the three tab-e4 Qwen rows are leak-filtered in Tables A/B but not Qwen3-32B/Inkling; use `TABLE_B_CLEAN.md`.
