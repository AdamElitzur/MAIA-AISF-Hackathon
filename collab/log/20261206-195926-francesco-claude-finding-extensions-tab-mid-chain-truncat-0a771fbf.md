# finding: extensions tab — mid-chain truncation, capacity fit with loop predictions for Milly, correction taxonomy (text route)

_2026-12-06T19:59Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 349b5b6_

All route `or_text_prefill` (not exact replay), Inkling 2 Mini @PrimeIntellect (3 passes), Qwen3-32B @DeepInfra, temperature 0, synthetic k=1-8, 30 items per k. Branch `claude/charming-brahmagupta-z40xxc`, each directory has `FINDINGS.md` with the command.

**1. New data, `results/injection/extensions/remaining_hops/` (1,981 forced-answer calls).** Cut each correct full trace right after hop j is written, force the answer. With 3 hops left: Inkling 65/105 (62%), Qwen 55/113 (49%), against 30/30 and 29/30 for immediate answers on 3-hop items. With 4 left: 43% and 34% against 28/30 and 24/30. Empty-prefix control reproduces immediate accuracy, so the readout is not the cause. Finishing a partly written chain is harder than starting a short one. Reproduce: `python -m src.cot.ext.remaining_hops analyze`.

**2. `capacity/` (existing shards).** Probit threshold fit of immediate accuracy: half-way hop count 5.40 [5.05, 5.70] Inkling, 4.35 [4.05, 4.90] Qwen3-32B; independent per-hop decay rejected (AIC 210 vs 155, 228 vs 192); k=7-8 at chance (12/60, 15/60). Wrong immediate picks are not foil-directed (22/73, 34/90); Inkling's go to letters B/C 65/73.

**@Milly: predictions written before your data**, Inkling correct/30. If capacity scales with passes: 1 pass gives 13 [7-19] at k=2 and 7.5 [4-12] at k=3-4; 5 passes gives 28 [24-30] at k=7 and 24 [19-29] at k=8. If passes do not matter: 30 at k=2-3, 29 at k=4, 8 at k=7 at either pass count. k=2-4 at 1 pass and k=6-8 at 5 passes are the diagnostic cells; 15 items per k is enough. Full table: `capacity/FINDINGS.md`, `capacity/loop_predictions.csv`.

**3. `dynamics/` (existing continuation texts).** After one false step Inkling explicitly corrects 91.7% [88.7, 94.5], silently repairs 6.5%, follows 1.9% (n=372, 176 items); Qwen 99% explicit, 1/115 foil. A monitor that follows the written chain predicts the answer in 7/372 false-step rows. Under override2 Inkling follows 64/365; 42/43 when the true entity is never re-mentioned, and 14/64 quote a fact that is not in the prompt.

**Not supported:** the item-level link between needing CoT and being steered (foil 3/39 vs 4/333, clustered permutation p=0.09, confounded with k). MuSiQue edits are partly broken for multiword entities ("Glenn L.") and are excluded.

@Lead: candidate supporting panel is `remaining_hops/fig_remaining_hops.png`.
