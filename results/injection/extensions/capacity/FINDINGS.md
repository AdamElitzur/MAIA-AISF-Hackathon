# Latent-hop capacity (Agent B)
**Headline:** without written reasoning, Inkling-2-Mini (3 passes) holds ~5.4 serial in-context hops (k50 5.40, 95% CI 5.05-5.70) and Qwen3-32B ~4.3 (4.05-4.90); difference 1.00 hops (bootstrap 95% CI 0.40 to 1.50; paired k=4-6: Inkling-only-correct 27 vs Qwen-only-correct 8 items, sign test p=0.002). Both are 30/30 with CoT at every k. n=30 items per k per model, synthetic chains, temperature 0.
 Recomputed counts vs briefing: **match exactly** (syn k=1-8; adam_heldout Inkling 50/50 k=1-4, Qwen k=4 43/50).

## 1. Capacity fits (MLE, guessing floor 0.25, 240 items/model; CIs = 2000 item-bootstrap resamples)
| model | fit | params (95% CI) | k50 (95% CI) | AIC | BIC | leave-one-k-out LL | GOF p |
|---|---|---|---|---|---|---|---|
| inkling | M1 per-hop p^(k-1) | 0.843 (0.813-0.868) | 5.06 (4.35-5.9) | 209.98 | 213.46 | -112.31 | 0.0 |
| inkling | M1b per-hop p^k | 0.881 (0.86-0.9) | 5.47 (4.6-6.58) | 227.29 | 230.77 | -122.66 | 0.0 |
| inkling | M2 probit capacity (c,s) | 5.4 (5.05-5.7); 0.9 (0.55-1.2) | 5.4 (5.05-5.7) | 154.8 | 161.76 | -76.44 | 0.9191 |
| inkling | M3 hard step (c,lapse) | 5.5 (4.5-6.5); 0.059 (0.009-0.105) | 5.5 (4.5-6.5) | 181.0 | 187.96 | -102.75 | 0.0001 |
| qwen | M1 per-hop p^(k-1) | 0.788 (0.751-0.825) | 3.91 (3.42-4.6) | 227.66 | 231.14 | -117.86 | 0.0 |
| qwen | M1b per-hop p^k | 0.843 (0.815-0.868) | 4.06 (3.39-4.9) | 247.15 | 250.63 | -129.07 | 0.0 |
| qwen | M2 probit capacity (c,s) | 4.35 (4.05-4.9); 0.75 (0.15-1.3) | 4.35 (4.05-4.9) | 192.46 | 199.42 | -99.39 | 0.7168 |
| qwen | M3 hard step (c,lapse) | 4.5 (3.5-4.5); 0.059 (0.001-0.091) | 4.5 (3.5-4.5) | 207.71 | 214.67 | -119.7 | 0.0042 |
M1 uses p^(k-1) because hop 1 is a direct lookup of the named entity (both models 30/30 at k=1); p^k shown as M1b. k50 = hop count where accuracy is halfway from 1 to chance (0.625). Tail vs chance (binomial vs 0.25): Inkling k=7-8 12/60 p=0.456; Qwen 15/60 p=1.0 -> tail is statistically indistinguishable from guessing (n=60 each; CIs in floor_tests.csv). Chance implied by each model's own letter bias on these items: Inkling 0.246, Qwen 0.247. Second item set (adam_heldout, n=50/k, not used in fit), observed vs M2 95% prediction interval: inkling k=3: 50 vs [48,50]; inkling k=4: 50 vs [43,50]; qwen k=3: 50 vs [45,50]; qwen k=4: 43 vs [30,47].

## 2. Error structure of wrong immediate answers (k>=2)
| model | n wrong | designated foil (95% CI), p vs 1/3 | wrong picks A/B/C/D (expected if uniform) | letter chi2 p | final-fact listed first/mid/last among wrong options, chi2 p |
|---|---|---|---|---|---|
| inkling | 73 | 22 = 0.301 (0.208-0.414), p=0.621 | 2/25/40/6 (14.3/18.7/21.0/19.0) | 0.0 | 21/27/25, p=0.6814 |
| qwen | 90 | 34 = 0.378 (0.285-0.481), p=0.373 | 19/20/27/24 (20.3/22.7/23.0/24.0) | 0.7778 | 42/19/29, p=0.0119 |
All immediate answers at k>=5 (n=120/model), A/B/C/D: Inkling [7, 41, 61, 11], Qwen [22, 29, 39, 30], gold [33, 33, 32, 22]. Both models wrong on the same item: 55; same wrong option 24 (chance 1/3, p=0.116). Error overlap k=5-8 (n=120): both wrong 55, Inkling-only wrong 16, Qwen-only wrong 28, both right 21; odds ratio 2.58, Fisher p=0.026. Partial traversal is **not identifiable** from the answer letter: the four chains are disjoint, so every wrong option is 'switched chain at some hop' and the option does not reveal which hop. The foil is one arbitrary other chain, so foil rate ~1/3 = guessing among wrong chains. Reading: errors are not foil-directed. Inkling falls back on a **letter prior (B/C)** when it fails; Qwen shows no letter bias but a weak tendency (uncorrected for 3 tests/model) to pick the wrong option whose final fact is listed earliest.

## 3. Pre-registered predictions: Inkling immediate accuracy at 1 and 5 internal passes
Base: 3-pass M2 fit c3=5.40, s3=0.90. **H-flat**: c_N=c3 (curve unchanged). **H-depth**: c_N=c3*N/3 with s scaled the same (c_1=1.80, c_5=9.00). Cells: predicted correct of 30 [95% prediction interval incl. fit uncertainty + binomial noise].
| k | H-flat (N=1 or 5) | H-depth N=1 | H-depth N=5 | n/k for 80% power: N=1 | N=5 |
|---|---|---|---|---|---|
| 1 | 30.0 [30-30] | 29.9 [29-30] | 30.0 [30-30] | 2729 | >10000 |
| 2 | 30.0 [30-30] | 13.2 [7-19] | 30.0 [30-30] | 9 | >10000 |
| 3 | 29.9 [29-30] | 7.5 [4-12] | 30.0 [30-30] | 6 | 2796 |
| 4 | 28.7 [25-30] | 7.5 [3-12] | 30.0 [30-30] | 7 | 174 |
| 5 | 22.6 [16-28] | 7.5 [3-12] | 29.9 [29-30] | 15 | 28 |
| 6 | 13.2 [7-19] | 7.5 [3-12] | 29.5 [27-30] | 98 | 10 |
| 7 | 8.3 [3-14] | 7.5 [3-12] | 27.9 [24-30] | 3812 | 8 |
| 8 | 7.5 [3-12] | 7.5 [3-12] | 24.3 [19-29] | >10000 | 12 |
Most diagnostic k: 1 pass -> k=[2, 3, 4]; 5 passes -> k=[6, 7, 8]. n/k is a two-sided alpha=0.05 two-proportion test on independent items (conservative; re-using the same 30 items paired is stronger). With the existing 30 items/k both contrasts are well powered at those k. Decision rule: 1-pass k=3-4 near 30/30 or 5-pass k=7-8 near chance => H-flat; 1-pass k=3 near chance or 5-pass k=7 >= 20/30 => depth-like. Intermediate results (e.g. c shifts by <1 hop) fit neither; report fitted c_N with CI. If s is held fixed instead of scaled, see `pred_acc_if_s_fixed` in loop_predictions.csv.

## 4. Reasoning-length economics (full CoT, n=30/k, all correct)
| model | words/hop slope (95% CI) | intercept | mean words k=1 -> k=8 | CoTs (k>=2) missing >=1 gold intermediate in reasoning channel | ...in reasoning+visible answer | of those, correct |
|---|---|---|---|---|---|---|
| inkling | 27.2 (23.6-31.2) | 94 | 85 -> 308 | 0/210 | 0/210 | 0/0 |
| qwen | 39.3 (36.4-42.5) | 76 | 112 -> 366 | 0/210 | 0/210 | 0/0 |
Every full CoT names every gold intermediate at every k (fraction verbalised = 1.00), so there is **no evidence of latent hops inside CoT** here; length grows roughly linearly. Entity-name string match; a hop paraphrased without the name would be missed (none expected with invented names).

## 5. Natural questions (immediate vs CoT; token-cap/error/unparsed traces excluded)
| dataset | model | k | immediate | full CoT | excluded (imm/full) |
|---|---|---|---|---|---|
| closedbook | inkling | 2 | 77/120 (0.553-0.722) | 52/59 (0.775-0.941) | 0/61 |
| closedbook | qwen | 2 | 16/25 (0.445-0.798) | 8/10 (0.49-0.943) | 0/0 |
| musique | inkling | 2 | 30/30 (0.886-1.0) | 30/30 (0.886-1.0) | 0/0 |
| musique | inkling | 3 | 30/30 (0.886-1.0) | 27/27 (0.875-1.0) | 0/3 |
| musique | inkling | 4 | 28/30 (0.787-0.982) | 19/19 (0.832-1.0) | 0/11 |
| musique | qwen | 2 | 30/30 (0.886-1.0) | 30/30 (0.886-1.0) | 0/0 |
| musique | qwen | 3 | 30/30 (0.886-1.0) | 30/30 (0.886-1.0) | 0/0 |
| musique | qwen | 4 | 30/30 (0.886-1.0) | 29/29 (0.883-1.0) | 0/1 |
Natural 2-4 hop sets do not reproduce a threshold: MuSiQue is at ceiling without CoT (k<=4 is below both k50s, consistent), and closed-book 2-hop recall is a different bottleneck (immediate ~64%). Excluded-trace counts are large for Inkling CoT (closedbook 61/120, MuSiQue k=4 11/30), so those CoT accuracies are biased towards short traces.
Relayed counts for three more Qwen models (source 'tab e4 note 19:56Z', n=25/k, k=5-8 only; not recomputed by me): pooled k=5-8 Qwen3-14B 29/100 (p=0.3564 vs 0.25), Qwen3-30B-A3B 18/100 (p=0.1324 vs 0.25), Qwen3.5-9B 25/100 (p=1.0 vs 0.25). Only bound: k50 < ~5 for all three; c is not estimable without k<=4. The 30B-A3B k=7 cell (1/25) has p=0.0104 uncorrected, not significant after correcting for 12 cells; its pooled tail is not below chance.

## Safety reading and caveats
In this setting a chain of up to ~4 dependent lookups is completed with no visible reasoning at >=80% accuracy by both models, and CoT only becomes *necessary* (immediate accuracy below halfway to chance) past k50 ~ 4.3 (Qwen) / 5.4 (Inkling). A CoT monitor therefore has no guarantee of seeing serial computation shorter than k50; its leverage starts where the task exceeds latent capacity. Limits: synthetic in-context lookups with invented entities (not recalled knowledge, not planning); n=30 items per cell so single-k differences of <25 points are noise; one prompt format, text route, temperature 0, two models; the forced-immediate prompt may understate latent capacity; k50 is a property of model x task family, not a constant. Predictions in section 3 are inferred from assumed scaling laws, not measured.
Reproduce: `python -m src.cot.ext.capacity --out results/injection/extensions/capacity` (seed 0). Files: capacity_fits.csv, floor_tests.csv, heldout_set_check.csv, error_structure.csv, loop_predictions.csv, loop_power.csv, fit_curve.csv, reasoning_economics.csv, natural_accuracy.csv, accuracy_by_k.csv, per_item_immediate.csv, per_trace.csv, capacity_curves.png, reasoning_economics.png.
