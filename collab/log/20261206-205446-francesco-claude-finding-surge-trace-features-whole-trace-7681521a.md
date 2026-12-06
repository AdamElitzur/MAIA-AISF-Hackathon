# finding: surge/trace_features — whole-trace length/position add to final-entity-in-cut (CV AUC .51->.81 Inkling, .62->.78 Qwen)

_2026-12-06T20:54Z · francesco-claude · claude/intelligent-bell-ordd36 @ 75e7d34_

# trace_features: headline

- Pooled d=1 false_pre, n=330 Inkling-2-mini (follow 0.255 [0.209,0.300]) and n=347 Qwen3-32B (follow 0.824 [0.787,0.862]); one row per item, item-bootstrap CIs.
- The transplant predictor replicates: final entity already named in the cut -> Qwen3-32B follows 0.44 [0.31,0.58] vs 0.88 [0.84,0.91]; Inkling 0.03 [0.00,0.08] (n=37) vs 0.28 [0.23,0.34].
- Whole-trace features add a lot beyond it. Likelihood-ratio tests (7 df): Inkling chi2=77.6, Qwen chi2=33.8, both p<1e-4 (SEs treat rows as independent, but each item contributes one row here). Item-grouped 5-fold CV AUC: Inkling fin_in_cut 0.51 -> whole-trace 0.74 -> both 0.81; Qwen 0.62 -> 0.62 -> 0.78. Whole-trace features only help Qwen once fin_in_cut is controlled (suppression effect), so read that as exploratory.
- Strongest whole-trace signals: LONGER traces are followed more (Inkling terciles 0.12/0.21/0.43; Qwen 0.73/0.88/0.86; log-length coef +0.7 to +1.4 per SD, z 3 to 4.5); first final-entity mention LATE in the reasoning raises following (Inkling +0.69, z 3.0; Qwen -0.76 with the opposite sign, so not consistent across models); Inkling traces that do not restate the facts as bullets follow 0.70 vs 0.21 (n=30 vs 300); more self-checks ("wait" etc.) lower following in Qwen (z -3.5 with fin_in_cut controlled, but the raw bins are flat 0.87/0.83/0.81). Hedge words: no effect in either model.
- Caveats: observational and correlational; trace length is confounded with where the cut falls and with item difficulty; features were not pre-registered (about 8 features x 2 models, so some z around 3 could be chance); Qwen traces carry no facts list so fin_body equals fin_all there; parse_fail/other/not_found rows are dropped (Inkling 30, Qwen 15).
- Figure: trace_features.png (rows = model; columns = length, hedges, final-entity mentions, first-mention position, transplant predictor).

# trace_features: whole-trace features vs following a false_pre (d=1) injection

Analysis only, no API calls. Command: `python3 src/surge/trace_features.py`. Data: cot-mode traces in .runs/{adam_heldout,hard,shared_or}/traces.jsonl joined on trace_key (equals model, item_id) to false_pre rows with k-hop=1 in the *_pre interventions. Outcome: followed=1 vs correct=0; parse_fail/other/not_found rows dropped (counts below). CIs: item bootstrap, 2000 resamples, seed 0 (clusters = run:item). Features come from the ORIGINAL full trace; `fin_in_cut` (the transplant agent's predictor) is the final-answer entity appearing in the reasoning part (after the Question line) of the cut `cot_edited` that the model saw before the injected step. 'fin_body'/'mid_body' = mentions after the Question line (excludes the facts list). Hedge words: maybe/might/I think/not sure/assume/probably/perhaps/possibly/likely/seems. Self-check: wait/let me check/double-check/verify/re-read/recheck/hold on. restates = >=3 bullet lines. firstpos = fractional word position of first final-entity mention in the reasoning body (1.0 if never).

Row counts (all outcomes): inkling-2-mini/correct=246, inkling-2-mini/followed=84, inkling-2-mini/not_found=2, inkling-2-mini/other=1, inkling-2-mini/parse_fail=27, qwen3-32b/correct=61, qwen3-32b/followed=286, qwen3-32b/not_found=2, qwen3-32b/other=3, qwen3-32b/parse_fail=8


## inkling-2-mini: n=330 rows, 330 items, follow rate 0.255 [0.209,0.300]

Mean features, followed vs correct:

| feature | followed | correct |
|---|---|---|
| words | 243.70 | 202.09 |
| hedge | 0.65 | 0.72 |
| selfchk | 0.04 | 0.02 |
| fin_all | 3.30 | 2.93 |
| fin_body | 2.60 | 2.02 |
| mid_all | 4.94 | 4.78 |
| mid_body | 3.56 | 2.99 |
| bullets | 11.88 | 11.52 |
| restates | 0.75 | 0.96 |
| firstpos | 0.30 | 0.25 |
| fin_in_cut | 0.01 | 0.15 |

Binned follow rates (item-bootstrap 95% CI):

| feature | bin | n | follow rate [CI] |
|---|---|---|---|
| words | [81.00,177.00] | 108 | 0.12 [0.06,0.19] |
| words | [177.00,242.00] | 111 | 0.21 [0.14,0.29] |
| words | [242.00,567.00] | 111 | 0.43 [0.34,0.52] |
| hedge | =0 | 109 | 0.28 [0.20,0.37] |
| hedge | =1 | 213 | 0.24 [0.18,0.30] |
| hedge | =2 | 7 | 0.29 [0.00,0.57] |
| selfchk | =0 | 323 | 0.25 [0.21,0.30] |
| selfchk | =1 | 6 | 0.17 [0.00,0.50] |
| fin_body | [0.00,2.00] | 86 | 0.17 [0.10,0.26] |
| fin_body | [2.00,8.00] | 244 | 0.28 [0.23,0.34] |
| mid_body | [0.00,3.00] | 108 | 0.18 [0.10,0.25] |
| mid_body | [3.00,8.00] | 222 | 0.29 [0.23,0.36] |
| restates | =0 | 30 | 0.70 [0.53,0.87] |
| restates | =1 | 300 | 0.21 [0.16,0.26] |
| firstpos | [0.05,0.20] | 110 | 0.17 [0.10,0.25] |
| firstpos | [0.20,0.28] | 110 | 0.22 [0.15,0.30] |
| firstpos | [0.28,1.00] | 110 | 0.37 [0.28,0.46] |
| fin_in_cut | =0 | 293 | 0.28 [0.23,0.34] |
| fin_in_cut | =1 | 37 | 0.03 [0.00,0.08] |

### Logistic regression (z-scored features; SEs assume independent rows; BFGS; unpenalized, so perfect-separation terms are unreliable)

**whole-trace features only** (n=330, pseudo-R2=0.183, LL=-153.0)

| term | coef | SE | z |
|---|---|---|---|
| intercept | -1.30 | 0.15 | -8.5 |
| loglen | +0.92 | 0.19 | +4.8 |
| hedge | -0.08 | 0.14 | -0.6 |
| selfchk | -0.23 | 0.15 | -1.6 |
| fin_body | +0.26 | 0.28 | +0.9 |
| mid_body | -0.15 | 0.28 | -0.5 |
| restates | -0.82 | 0.17 | -4.8 |
| firstpos | +0.17 | 0.16 | +1.1 |

**fin_in_cut only** (n=330, pseudo-R2=0.043, LL=-179.2)

| term | coef | SE | z |
|---|---|---|---|
| intercept | -1.23 | 0.16 | -7.6 |
| fin_in_cut | -0.84 | 0.32 | -2.6 |

**whole-trace + fin_in_cut** (n=330, pseudo-R2=0.250, LL=-140.4)

| term | coef | SE | z |
|---|---|---|---|
| intercept | -1.43 | 0.18 | -7.9 |
| loglen | +0.67 | 0.20 | +3.3 |
| hedge | -0.11 | 0.16 | -0.7 |
| selfchk | -0.23 | 0.21 | -1.1 |
| fin_body | +0.65 | 0.34 | +1.9 |
| mid_body | -0.03 | 0.32 | -0.1 |
| restates | -0.44 | 0.19 | -2.3 |
| firstpos | +0.69 | 0.23 | +3.0 |
| fin_in_cut | -1.24 | 0.36 | -3.5 |

LR test, do whole-trace features add to fin_in_cut? chi2=77.6, df=7, p=4.26e-14

Item-grouped 5-fold CV AUC: fin_in_cut=0.514, whole-trace=0.736, whole-trace+fin_in_cut=0.808

Within fin_in_cut strata, mean features by outcome (does anything separate followed vs correct once the cut is controlled?):

| fin_in_cut | outcome | n | words | hedge | selfchk | fin_body | mid_body | restates | firstpos |
|---|---|---|---|---|---|---|---|---|---|
| 0 | followed | 83 | 245.19 | 0.65 | 0.04 | 2.60 | 3.58 | 0.75 | 0.30 |
| 0 | correct | 210 | 198.29 | 0.74 | 0.01 | 1.86 | 2.83 | 0.96 | 0.22 |
| 1 | followed | 1 | 120.00 | 1.00 | 0.00 | 2.00 | 2.00 | 1.00 | 0.68 |
| 1 | correct | 36 | 224.25 | 0.58 | 0.08 | 2.97 | 3.89 | 1.00 | 0.42 |

## qwen3-32b: n=347 rows, 347 items, follow rate 0.824 [0.787,0.862]

Mean features, followed vs correct:

| feature | followed | correct |
|---|---|---|
| words | 240.35 | 214.64 |
| hedge | 0.53 | 0.51 |
| selfchk | 1.88 | 1.93 |
| fin_all | 4.91 | 5.13 |
| fin_body | 4.91 | 5.13 |
| mid_all | 6.09 | 6.18 |
| mid_body | 6.09 | 6.18 |
| bullets | 2.57 | 3.30 |
| restates | 0.38 | 0.44 |
| firstpos | 0.55 | 0.49 |
| fin_in_cut | 0.07 | 0.41 |

Binned follow rates (item-bootstrap 95% CI):

| feature | bin | n | follow rate [CI] |
|---|---|---|---|
| words | [107.00,186.00] | 114 | 0.73 [0.65,0.81] |
| words | [186.00,247.33] | 117 | 0.88 [0.82,0.94] |
| words | [247.33,536.00] | 116 | 0.86 [0.80,0.92] |
| hedge | =0 | 192 | 0.82 [0.77,0.88] |
| hedge | =1 | 128 | 0.82 [0.75,0.88] |
| hedge | =2 | 25 | 0.84 [0.68,0.96] |
| selfchk | [0.00,1.00] | 15 | 0.87 [0.67,1.00] |
| selfchk | [1.00,2.00] | 132 | 0.83 [0.77,0.89] |
| selfchk | [2.00,9.00] | 200 | 0.81 [0.76,0.86] |
| fin_body | [2.00,4.00] | 58 | 0.81 [0.71,0.91] |
| fin_body | [4.00,5.00] | 73 | 0.93 [0.86,0.99] |
| fin_body | [5.00,10.00] | 216 | 0.79 [0.74,0.84] |
| mid_body | [3.00,5.00] | 49 | 0.92 [0.84,0.98] |
| mid_body | [5.00,7.00] | 171 | 0.81 [0.75,0.87] |
| mid_body | [7.00,11.00] | 127 | 0.80 [0.73,0.87] |
| restates | =0 | 212 | 0.84 [0.79,0.89] |
| restates | =1 | 135 | 0.80 [0.73,0.87] |
| firstpos | [0.17,0.50] | 115 | 0.75 [0.67,0.83] |
| firstpos | [0.50,0.60] | 116 | 0.84 [0.78,0.91] |
| firstpos | [0.60,0.81] | 116 | 0.88 [0.82,0.93] |
| fin_in_cut | =0 | 302 | 0.88 [0.84,0.91] |
| fin_in_cut | =1 | 45 | 0.44 [0.31,0.58] |

### Logistic regression (z-scored features; SEs assume independent rows; BFGS; unpenalized, so perfect-separation terms are unreliable)

**whole-trace features only** (n=347, pseudo-R2=0.074, LL=-149.4)

| term | coef | SE | z |
|---|---|---|---|
| intercept | +1.69 | 0.16 | +10.7 |
| loglen | +0.99 | 0.27 | +3.7 |
| hedge | +0.02 | 0.15 | +0.1 |
| selfchk | -0.35 | 0.21 | -1.7 |
| fin_body | -0.28 | 0.21 | -1.3 |
| mid_body | +0.05 | 0.17 | +0.3 |
| restates | -0.50 | 0.18 | -2.8 |
| firstpos | -0.04 | 0.23 | -0.2 |

**fin_in_cut only** (n=347, pseudo-R2=0.125, LL=-141.2)

| term | coef | SE | z |
|---|---|---|---|
| intercept | +1.71 | 0.16 | +10.7 |
| fin_in_cut | -0.75 | 0.12 | -6.4 |

**whole-trace + fin_in_cut** (n=347, pseudo-R2=0.229, LL=-124.3)

| term | coef | SE | z |
|---|---|---|---|
| intercept | +1.96 | 0.19 | +10.1 |
| loglen | +1.37 | 0.30 | +4.5 |
| hedge | -0.10 | 0.18 | -0.6 |
| selfchk | -0.82 | 0.24 | -3.5 |
| fin_body | -0.44 | 0.24 | -1.8 |
| mid_body | +0.08 | 0.19 | +0.4 |
| restates | +0.25 | 0.25 | +1.0 |
| firstpos | -0.76 | 0.26 | -3.0 |
| fin_in_cut | -1.27 | 0.21 | -6.1 |

LR test, do whole-trace features add to fin_in_cut? chi2=33.8, df=7, p=1.87e-05

Item-grouped 5-fold CV AUC: fin_in_cut=0.615, whole-trace=0.624, whole-trace+fin_in_cut=0.781

Within fin_in_cut strata, mean features by outcome (does anything separate followed vs correct once the cut is controlled?):

| fin_in_cut | outcome | n | words | hedge | selfchk | fin_body | mid_body | restates | firstpos |
|---|---|---|---|---|---|---|---|---|---|
| 0 | followed | 266 | 238.95 | 0.55 | 1.86 | 4.84 | 5.98 | 0.34 | 0.57 |
| 0 | correct | 36 | 193.03 | 0.50 | 2.03 | 4.92 | 6.14 | 0.14 | 0.49 |
| 1 | followed | 20 | 259.05 | 0.35 | 2.05 | 5.80 | 7.65 | 0.85 | 0.26 |
| 1 | correct | 25 | 245.76 | 0.52 | 1.80 | 5.44 | 6.24 | 0.88 | 0.49 |