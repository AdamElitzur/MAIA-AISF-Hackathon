# Repeated corruption: does re-inserting the false step wear the model down?

Text route (OpenRouter assistant prefill, not exact replay), Francesco's published continue-from-edit rows, Qwen3-32B @DeepInfra and Inkling 2 Mini @PrimeIntellect, temperature 0. The model keeps reasoning after the edit. 0 = the true step is written (control). 1 = one false step. 2 = the false step is written again if the model restores the true one. Outcomes use `classify_outcome`. Followed = final answer is the decoy the false step points to. Percentages average within puzzle first; intervals are a bootstrap over puzzles (2,000 draws).

| Puzzles | Model | 0 insertions | 1 insertion | 2 insertions |
| --- | --- | ---: | ---: | ---: |
| Frozen, 2-4 hops (150) | Qwen3-32B | 0/300 | 1/300 (0.2%) | 1/300 (0.2%) |
| Frozen, 2-4 hops (150) | Inkling 2 Mini | 0/300 | 2/300 (0.4%) | **55/300 (16.4%, 12.2-20.9)** |
| Frozen, 5-8 hops (150) | Inkling 2 Mini | 0/724 | 69/724 (8.1%, 6.0-10.3) | **186/721 (26.6%, 22.9-30.4)** |
| Synthetic, 1-5 hops (120) | Qwen3-32B | 0/300 | 2/300 (0.5%) | 3/300 (0.8%) |
| Synthetic, 1-5 hops (120) | Inkling 2 Mini | 1/300 (0.3%) | 1/300 (0.2%) | **30/300 (10.7%, 7.0-14.8)** |
| Synthetic, 6-8 hops (75-76) | Qwen3-32B | 0/436 | 9/435 (2.1%) | 12/433 (2.7%) |
| Synthetic, 6-8 hops (89) | Inkling 2 Mini | 0/509 | 31/509 (5.8%, 3.7-8.1) | **53/509 (10.2%, 7.9-12.5)** |

Reading: one false step is almost always corrected by both models. A second insertion moves Inkling 2 Mini to the decoy in 10-27% of rows, most on the longest frozen puzzles, and does not move Qwen3-32B. Qwen3-32B has not been run on the frozen 5-8 hop set.

Limits:
- The export does not record how many insertions happened in each row. The second one is made only when the model restores the true step, which it does in about 99% of single-insertion rows on the 1-5 hop sets.
- Three insertions were not run.
- 48 Inkling rows (17 synthetic 6-8 hops, 31 frozen 5-8 hops) are labelled `silent_recovery` (right answer, true step not rewritten in the last continuation). In all 48 the true entity is still present earlier in the prefix, because the runner rewrites only the first mention. They are not evidence of hidden recovery. In the one I read, the model attached the true chain's next fact to the false name and went on to the right answer.
- Rows share puzzles (several steps per puzzle), hence the bootstrap over puzzles.

Complete: 8,600 rows scored (published rows as of 3:41 p.m. EST; the synthetic 6-8 hop counts grew since the first version). Reproduce without a model call:

```sh
R=results/injection/text_route
python -m src.inject.injection repeated --run frozen_k2-4=$R/adam_heldout/shards --run frozen_k5-8=$R/adam_heldout_h58/shards \
  --run synthetic_k6-8=$R/hard/shards --run synthetic_k1-5=$R/shared_or/shards --out results/corruption/repeated
```
