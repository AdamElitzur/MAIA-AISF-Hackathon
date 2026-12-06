> **Update 21:02 UTC.** The Qwen3-32B continue-arm counts below (15/888 single, 23/877 re-imposed) were computed while the shards were still growing. Re-running `python -m src.cot.ext.stats` on the final shards gives single false step followed 20/1,120 (1.8%) and re-imposed 36/1,110 (3.2% [2.2, 4.4]); at k<=5 the re-imposed rate is 9/596. `claims.csv` and `extra.json` are regenerated; the prose table below still shows the earlier counts. Inkling counts are unchanged (65/1,109; 206/1,105).

# STATS: claims ledger for the extensions work (no model calls)

**Headline.** Every cut/reduction/continuation/transplant/record claim recomputes exactly from rows and 21 of 23 tests survive Holm (the 2 that do not are the paraphrase nulls, where "no change" is the claim); the one claim that does NOT hold is "one false step is corrected ~98%": `dynamics/` ran on a partial ~19:48 shard snapshot, and on the current shards Inkling follows a single false step in 65/1109 rows (5.9%), rising to 19% at k=7.

Bears on Q1 (capacity), Q2 (cuts), Q3 (false steps). Supports the established Q1/Q2 explanation; qualifies Q3. Text route (OpenRouter prefill, not exact replay), Inkling 2 Mini@PrimeIntellect (3 passes), Qwen3-32B@DeepInfra, temperature 0. Intervals: item-clustered bootstrap, 2,000 resamples, seed 0. Paired tests: exact sign test over items (= exact McNemar; every paired contrast here has exactly 1 cell per item). Full ledger with quoted values: `claims.csv`.

## Ledger (estimate [95% item-bootstrap CI]; p; Holm over 23 tests)
| claim | model | n items | recomputed | p (Holm) | source | match |
|---|---|---|---|---|---|---|
| k50 immediate, M2 probit | Ink / Qwen | 240 / 240 | 5.40 [5.05, 5.75] / 4.35 [4.00, 4.85] | - | 5.40 [5.05,5.70] / 4.35 [4.05,4.90] ("~4.3") | point yes; CI ±0.05 |
| k50 difference | both | 240 | +1.05 [0.45, 1.50]; k=4-6 sign 27 vs 8 | 0.002 (0.008) | 1.00 [0.40,1.50] | 1.00 was bootstrap median; point is 1.05 |
| 7-8 hop floor | Ink / Qwen | 60 / 60 | 12/60 [10,30]% / 15/60 [15,37]% | vs 0.25: 0.46 / 1.0 | 12/60, 15/60 | yes (at chance) |
| cut 3 left (derived) vs native 3-hop immediate (unpaired) | Ink | 95+30 | 61/95 vs 30/30, -35.8 [-45.3,-26.3] pp | Fisher 3e-5 (3e-4) | 61/95 vs 30/30 | yes |
| same | Qwen | 113+30 | 55/113 vs 29/30, -48.0 [-58.4,-36.0] | 4e-7 (6e-6) | 55/113 vs 29/30 | yes |
| cut vs fresh sub-question, paired, synthetic | Ink | 95 | 61/95 vs 95/95, -35.8 [-45.3,-26.3] | 1e-10 | 65/105 vs 105/105 (all cuts) | yes on d1 |
| same | Qwen | 113 | 55/113 vs 91/113, -31.9 [-41.6,-21.2] | 4e-8 | same | yes |
| cut vs fresh, frozen items | Ink / Qwen | 63 / 70 | +42.9 [30.2,55.6] / +34.3 [21.4,47.1] | 1e-8 / 8e-6 | +43 [30,56] / +34 [21,47] | yes |
| reduction sentence vs cut (synthetic, derived reduction subset) | Ink / Qwen | 45 / 52 | 43/45 vs 30/45 +28.9 [13.3,44.4] / 40/52 vs 23/52 +32.7 [17.3,48.1] | 0.001 / 2e-4 | 43/45, 40/52 | yes |
| reduction vs cut, frozen | Ink / Qwen | 63 / 70 | +33.3 [22.2,44.4] / +18.6 [5.7,31.4] | 1e-6 / 0.011 (0.033) | +33 / +19 | yes; Qwen weakest survivor |
| continuation <=100 tok vs cut | Ink / Qwen | 45 / 52 | 43/45 vs 30/45 +28.9 / 52/52 vs 23/52 +55.8 | 2e-4 / 4e-9 | 45/50 (all), 52/52 | yes |
| paraphrase vs own trace, 1 left | Ink / Qwen | 83 / 112 | +1.2 [-2.4,4.8] / 0.0 [0,0] | 1 / 1 | +1 [-2,6] / 0 | yes (null) |
| last entity only vs no reasoning | Ink / Qwen | 119 / 113 | 109/119 vs 43/119 +55.5 / 101/113 vs 35/113 +58.4 | 5e-19 | 109/119 vs 43/120; 101/113 vs 36/120 | yes (baseline paired) |
| other model's trace vs own, 1 left | Ink / Qwen | 112 | +12.5 [6.3,18.8] / -20.5 [-27.7,-13.4] | 1e-4 / 2e-7 | +12.5 / -20.5 | yes |
| other model's trace vs no reasoning, 1 left | Ink / Qwen | 112 | 110/112 vs 41/112 / 88/112 vs 35/112 | <1e-12 | "works" | yes, but Qwen reading Inkling loses 20 pp |
| single false step not followed (continue) | Ink | 359 (1,109 rows) | 1044/1109 = 94.1% [92.3, 96.0] | - | 365/372 = 98.1% | **no** (snapshot) |
| same | Qwen | 325 (888) | 873/888 = 98.3% [97.2, 99.2] | - | 114/115 | ~yes |
| re-imposed false step followed | Ink | 359 (1,105) | 206/1105 = 18.6% [16.2, 21.0] | - | 64/365 = 17.5% | close; n 3x |
| same | Qwen | 324 (877) | 23/877 = 2.6% [1.5, 3.8] | - | 1/107 = 0.9% | no (snapshot) |
| fact-check monitor recall, continue arms | Ink / Qwen | 176 / 26 | 323/323 / 41/41 (100%) | - | 323/323, 41/41 | yes (rows = quotecheck/row_flags.csv) |
| fact-check false alarms on recovering rows | Ink / Qwen | 439 / 342 | 85/2310 = 3.7% [2.6,5.0] / 34/1790 = 1.9% [0.9,3.3] | - | 0-11% per cell | consistent |

Single false step, Inkling, foil rate by k (current shards): k=2-3 0/240, k=4 2/240, k=5 2/120, k=6 10/140 (7%), k=7 34/177 (19%), k=8 17/192 (9%). Re-imposed: 12.5-22.6% at every k. Qwen single step <=4% at every k.

## Reconciliations
- (a) "Derived cut": use **d1 = prefix names chain entities 1..j** (`remaining_hops`, 61/95). It targets the known pitfall (fact-list copying) directly; requiring the start entity (d0, 53/85) drops cuts only because the model did not repeat a name already in the question, and 49/79 (transplant; we get 48/79) adds a pairing constraint (both models have the cell), not a definition. Cut vs fresh under each (`derived_defs.csv`): Inkling -35.8 [-45,-26] (d1), -37.6 (d0), -39.2 (pair), -38.1 (all cuts); Qwen unaffected (d1 = d0 = all). No conclusion changes.
- (b) `hard` row counts: `quotecheck/` (run 20:28) read the current shards (snapshot refresh 20:23): Inkling hard single step 509 rows, k=6-8, 61 foil. `dynamics/` (run 19:58) read the ~19:48 snapshot: hard Inkling 21 rows at k=6 only, adam_heldout 52 rows (now 300), Qwen shared_or only. Inferred from file times and `dynamics/denominators.csv`; I ran no git. All dynamics rates should be re-run on current shards before quoting.
- (c) `mechanism` 2,665 calls = 2,563 forced-readout rows + 102 continuation calls (50+52 cells): `cont_w8/w25/full` are three separate force calls on one continuation (`mechanism.py` l.132-138). SUMMARY's "2,359 distinct calls" is wrong.
- (d) Re-imposed 17.5% (64/365) vs 16% (56/349): the 16% (`taxonomy_by_k.csv`) excludes the 16 hard k=6 rows (8 foil): 64-8=56, 365-16=349. Both are superseded by 206/1105 = 18.6% [16.2, 21.0] on current shards.

## Multiplicity and dependence
23 tests of "no difference"; 21 reject at Holm 0.05 (weakest: Qwen reduction on frozen items, Holm p = 0.033). Restricting to one cut per item changes nothing for cut contrasts (each already has exactly one cell per item at fixed hops-left). For the false-step rates, first hop per item: Inkling not-followed 338/359 = 94.2%, re-imposed followed 69/359 = 19.2%; Qwen 322/325, 7/324. No conclusion flips.

## Presenter list
- **Safe:** k50 5.4 (Inkling) vs 4.35 (Qwen), difference ~1 hop [0.45, 1.5]; 7-8 hops at chance; cut with 3 left loses 32-36 pp vs a fresh sub-question, replicated on frozen items (+43, +34); one reduction sentence recovers 19-33 pp; last entity name carries ~55 pp; paraphrase changes nothing; fact-check monitor caught all steered continue-arm answers at 2-4% pooled false alarms.
- **With a qualifier:** "one false step is corrected": 99% at k<=5, 94% pooled, Inkling follows 19% at k=7; re-imposed Inkling follow rate say "~19% [16, 21]"; transplant "works" at 1 left (Qwen reading Inkling's trace loses 20 pp); Qwen reduction on frozen items +19 [6, 31]; monitor recall is on continue arms only (chance on pre-answer arms).
- **Do not say:** "98-99% corrected" without the k caveat; "Qwen re-imposed 0.9%" (it is 2.6% [1.5, 3.8]); "2,359 calls"; any dynamics number as final (partial snapshot); k50 difference "1.00" as a point estimate.
- Not recomputed: dynamics taxonomy labels (explicit vs silent, latency, fabricated quotes) - need a dynamics re-run on current shards; monitor flags taken from `quotecheck/row_flags.csv`, not re-derived from text.

Reproduce: `python -m src.cot.ext.stats` (no model calls; ~1 min). Writes `claims.csv`, `derived_defs.csv`, `reconcile.csv`, `extra.json`, `fig_claims.png`.
