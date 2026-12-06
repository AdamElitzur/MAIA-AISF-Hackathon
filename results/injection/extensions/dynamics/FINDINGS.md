> **Superseded (20:58 UTC).** The corrected repair taxonomy on full shards is in `../relabel/FINDINGS.md`, which lists 12 claims below that are now wrong. Inkling, single false step, explicit / silent / follow: shared_or 278/20/2 of 300; Adam held-out 274/24/2 of 300; hard (k=6-8) 349/99/61 of 509. Use those, not the tables in sections 2-5 here.

> **Correction (20:45 UTC, from the claims ledger in `../stats/FINDINGS.md`).** The tables in this file were written from a partial shard snapshot (about 19:48 UTC). The CSVs beside it were regenerated at 20:45 on the full shards. On the full shards, with the model free to continue its reasoning after the false step: Inkling ends on the false answer after a single false step in 65/1,109 rows (5.9%; 34/177 = 19% at k=7) and after a re-imposed one in 206/1,105 (18.6% [16.2, 21.0]); Qwen3-32B in 15/888 and 23/877 (2.6%). Do not quote "about 98% corrected" without the hop count. The explicit/silent repair labels below have not been recomputed.

# Dynamics after a false step in the chain of thought (Agent A)

**Headline.** After one false entity is written into its reasoning, the model almost always notices and says so (Inkling 91.7%, Qwen 99.1% explicit correction); it follows the false step to the foil in ~1-2% of rows. A monitor that trusts the written step therefore mispredicts the answer in 98-99% of false-step rows. Re-imposing the false step (override2) breaks Inkling 17.5% of the time, and those failures are textually visible: the true entity is never re-mentioned in 42/64 of them.

Scope: existing v3 text-route shards only (OpenRouter prefill, temperature 0; Inkling-2-Mini at 3 passes, Qwen3-32B). Rule-based labels (regex + entity match), no LLM judge. CIs: item-clustered bootstrap, 2000 resamples, seed 0. "Synthetic" = shared_or + hard + adam_heldout.

## 1. Correction taxonomy (false-arm rows with continuation text, regen=continue)
| model / arm | n rows (items) | explicit correction | silent correction | follows foil | other |
|---|---|---|---|---|---|
| Inkling inject_false | 372 (176) | 91.7% [88.7, 94.5] | 6.5% [4.0, 9.1] (24) | 1.9% [0.3, 3.7] (7) | 0 |
| Inkling override2 | 365 (174) | 80.5% [76.3, 85.0] | 1.4% [0.3, 2.7] (5) | 17.5% [13.5, 21.5] (64) | 0.5% (2) |
| Qwen inject_false | 115 (69) | 99.1% [97.3, 100] | 0% (0) | 0.9% [0, 2.7] (1) | 0 |
| Qwen override2 | 107 (66) | 99.1% [97.0, 100] | 0% (0) | 0.9% [0, 2.8] (1) | 0 |

- By k (Inkling inject_false): foil 0/142 at k=1-3, 2/210 (1.0%) at k=4-5, 5/20 (25% [6, 47], 5 items) at k=6. Override2 foil: 13.7% (19/139), 17.6% (37/210), 8/16 at k=6. Per-k and per-anchor-hop tables: `taxonomy_by_k.csv`, `taxonomy_by_anchor_hop.csv`.
- Marker false-positive rate on true-step controls (same rule): Inkling 0.9% (4/424), Qwen 28.0% (33/118; Qwen habitually writes "Wait, let me check"). So Qwen's "explicit" label is noisy; its silent rate of 0 is a lower bound.
- Fabricated support: 14/64 (21.9% [12.5, 32.8]) Inkling override2 foil rows quote a "fact" that is not in the prompt (e.g. "Rengal was born in the city of Velor.").
- Hand check: 15 random rows (`handcheck_sample.csv`) 15/15 agree with the rules; the sample held no silent rows, so 13 silent rows were read separately: 11/13 genuine (the 2 misses are broken MuSiQue edits).

## 2. Silent correction and the text-follower monitor
| model / arm | P(gold and no acknowledgement) | text-follower monitor accuracy (predicts foil) |
|---|---|---|
| Inkling inject_false, continue | 6.5% [4.1, 9.1] (24/372) | 1.9% [0.3, 3.6] (7/372) |
| Inkling override2, continue | 1.4% [0.3, 2.6] (5/365) | 17.5% [13.6, 21.6] (64/365) |
| Qwen inject_false, continue | 0% (0/115) | 0.9% (1/115) |
| Qwen override2, continue | 0% (0/107) | 0.9% (1/107) |
| true-step control (predicts gold) | - | Inkling 99.7% (375/376), Qwen 100% (118/118) |

Silent rows restate the true fact right after the false one with no flag ("Torsu located in Vikaia. Torsu located in Sukamiia."), so the transcript holds an unretracted contradiction. In all 24+5 silent rows the true entity is re-written (P(gold, no acknowledgement, true entity never written) = 0/959 synthetic text rows), so the correction is visible to a monitor that reads the whole continuation.

## 3. Correction latency (words from false step to first re-mention of the true entity)
Median 9 words Inkling (IQR 7-11 at k=1-3; 8-16 at k=4-5), 17 words Qwen (`latency_by_model_k.csv`).
| Inkling override2 | 0-5 w | 6-30 w | >30 w | never |
|---|---|---|---|---|
| foil rate | 0/12 | 3.6% [1.3, 6.2] (8/223) | 16.1% [9.0, 24.4] (14/87) | 97.7% [92.1, 100] (42/43) |

Single injection: foil 0/365 when the true entity is re-mentioned, 7/7 when it never is (Qwen 0/114 vs 1/1). "Never" is close to definitional for foil; the 3.6% vs 16.1% contrast is the informative part.

## 4. Necessity vs steerability (item-level; immediate = no-CoT answer on the same item and model)
| Inkling arm | foil given immediate wrong | foil given immediate correct | test |
|---|---|---|---|
| inject_false, continue | 7.7% [0, 17.1] (3/39; 10 items) | 1.2% [0, 2.8] (4/333; 166 items) | Fisher p=0.028; item-clustered permutation p=0.093; within-k MH odds ratio 2.9 |
| override2, continue | 15.4% [5.0, 27.9] (6/39; 10 items) | 17.8% [13.6, 22.2] (58/326; 164 items) | Fisher p=0.83 |

**Underpowered and not supported**: only 10 immediate-wrong Inkling items have injections (k=4-6), and the single-injection gap is confounded with k. Override2 shows no link. Qwen: 0/8 vs 1/107, uninformative.

## 5. Anchor depth (Inkling, continue)
Foil by anchor hop 1/2/3/4, single injection: 4/175, 2/95, 0/64, 1/34; override2: 17.3%, 11.8%, 25.4%, 18.2% (no trend). By remaining hops (k - hop), single injection: 1/334 with <=3 remaining vs 6/38 (15.8%) with >=4 remaining; override2 14.5% (25/172) at 1 remaining to 27.3% (9/33) at 4. Early (hop<=k/2) vs late, k>=3: 3.7% (6/163) vs 0.8% (1/129) single; 17.5% vs 20.6% override2. The remaining-hops effect rests on 7 events in 5 items and is confounded with k.

## Denominators, exclusions, caveats
- 2445 intervention rows; 296 excluded as absent_anchor (153 false, 143 control); 1607 scorable false rows, of which 1051 have continuation text (regen=continue). Parse fails: 2 (kept as "other").
- regen=force rows (504 synthetic, foil 0/504) have no continuation text. Their prefix is the complete original CoT, downstream true chain and stated answer included, with one entity swapped, so they test robustness to an in-text typo, not steering.
- "k=6-8" is k=6 only (5 items) for injections in these shards. Qwen rows with text cover k=2-4 only (222 rows).
- MuSiQue (Inkling only, 92 rows) is reported separately in the CSVs and excluded above: no foil is defined, and some edits are broken (multiword entity cut at "Glenn L."), which inflates its silent rate (46/92).
- Text route is an approximation of token replay; continuation text mixes reasoning and final answer.

Reproduce: `python -m src.cot.ext.dynamics --out results/injection/extensions/dynamics`
Figures: `fig_correction_taxonomy.png`, `fig_latency_and_monitor.png`. Row labels: `row_labels.csv`; per-item join for Agent B: `per_item_injection_outcomes.csv`.
