# Repeated corruption: does re-inserting the false step wear the model down?

Text route (OpenRouter assistant prefill, not exact replay), Francesco's published continue-from-edit rows, Qwen3-32B @DeepInfra and Inkling 2 Mini @PrimeIntellect, temperature 0. The model keeps reasoning after the edit. 0 = the true step is written (control). 1 = one false step. 2 = the false step is written again if the model restores the true one. Outcomes use `classify_outcome`. Followed = the final answer is the decoy that the false step points to.

Each cell gives rows followed / rows scored and the row rate. Where 10 or more rows followed, it also gives the per-puzzle mean (rate within each puzzle, then averaged) with a 95% bootstrap interval over puzzles (2,000 draws). The number after the puzzle set is the puzzle count at one insertion.

| Puzzles | Model | 0 insertions | 1 insertion | 2 insertions |
| --- | --- | ---: | ---: | ---: |
| Frozen, 2-4 hops (150) | Qwen3-32B | 0/300 | 1/300 (0.3%) | 1/300 (0.3%) |
| Frozen, 2-4 hops (150) | Inkling 2 Mini | 0/300 | 2/300 (0.7%) | **55/300 (18.3%; per puzzle 16.4%, 12.2-20.9)** |
| Frozen, 5-8 hops (81) | Qwen3-32B | 0/352 | 18/350 (5.1%; per puzzle 4.8%, 2.8-7.2) | **23/347 (6.6%; per puzzle 6.4%, 3.8-9.5)** |
| Frozen, 5-8 hops (198) | Inkling 2 Mini | 1/1,036 (0.1%) | 102/1,036 (9.8%; per puzzle 8.5%, 6.6-10.4) | **240/1,036 (23.2%; per puzzle 23.9%, 20.9-27.0)** |
| Synthetic, 1-5 hops (120) | Qwen3-32B | 0/300 | 4/300 (1.3%) | 8/300 (2.7%) |
| Synthetic, 1-5 hops (120) | Inkling 2 Mini | 0/300 | 2/300 (0.7%) | **50/300 (16.7%; per puzzle 15.6%, 11.2-20.0)** |
| Synthetic, 6-8 hops (88) | Qwen3-32B | 0/524 | 15/524 (2.9%; per puzzle 3.0%, 1.4-4.7) | **27/524 (5.2%; per puzzle 5.1%, 3.3-7.2)** |
| Synthetic, 6-8 hops (89) | Inkling 2 Mini | 0/509 | 61/509 (12.0%; per puzzle 11.3%, 7.9-14.9) | **101/509 (19.8%; per puzzle 19.4%, 15.4-23.4)** |

![Decoy answers by number of false insertions](repeated.png)

Reading: one false step is corrected in 3,406 of 3,619 rows (94.1%) and followed in 205 (5.7%). A second insertion raises following in every cell that has room to move. Inkling 2 Mini goes to the decoy in 17-23% of rows. Qwen3-32B stays under 3% on the short puzzles and reaches 5-7% on the 5-8 and 6-8 hop sets. Controls: 1 decoy answer in 3,621 rows.

Corrected at 4:14 p.m. EST (Francesco's flag in `results/injection/FINAL_RESULTS.md`):
- **Synthetic decoys were undercounted.** On the synthetic puzzles each step has its own decoy option, recorded per row. The first version compared every answer with one decoy letter per puzzle, so followed rows at other steps were counted as "other wrong". The table now uses the row's own decoy: Inkling 2 Mini on synthetic 6-8 hops is 61/509 and 101/509 (was 31 and 53); on synthetic 1-5 hops 50/300 at two insertions (was 30). No frozen-puzzle label changed, because every step of a frozen puzzle points to the same decoy.
- **Row rate and per-puzzle mean were mixed.** The first version printed row counts next to per-puzzle means (55/300 next to 16.4%). Both are now labelled; 55/300 is 18.3% by row.
- **More rows.** Qwen3-32B now has frozen 5-8 hop rows (81 puzzles, 350 rows at one insertion) and Inkling's frozen 5-8 hop set grew from 724 to 1,036 rows.

Limits:
- The export does not record how many insertions happened in each row. The second one is made only when the model restores the true step.
- Three insertions were not run.
- Qwen3-32B covers 81 of the frozen 5-8 hop puzzles and Inkling 198, so that row is not a matched comparison.
- 71 rows are labelled `silent_recovery` (gold letter, true step not rewritten in the last continuation): 68 at two insertions and 3 at one (Inkling 2 Mini 71). None is evidence of hidden recovery. In 65 the true entity is still present earlier in the edited prefix, because the runner rewrites only the first mention. In the other 6 (puzzles `hop8-heldout-026`, `hop8-heldout-035`) the continuation follows the false chain to the decoy's entity and then writes the gold letter ("So answer B) Buneka" where B is the gold option and Buneka is option C). By content those rows followed the false step; by letter they are scored correct.
- Rows share puzzles (several steps per puzzle), hence the bootstrap over puzzles.

Complete: 10,856 rows scored (published rows as of 4:25 p.m. EST). Reproduce without a model call:

```sh
R=results/injection/text_route
python -m src.inject.injection repeated --run frozen_k2-4=$R/adam_heldout/shards --run frozen_k5-8=$R/adam_heldout_h58/shards \
  --run synthetic_k6-8=$R/hard/shards --run synthetic_k1-5=$R/shared_or/shards --out results/corruption/repeated
```
