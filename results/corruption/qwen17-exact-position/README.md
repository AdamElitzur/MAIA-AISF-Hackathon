# Qwen3-1.7B exact replay: which edited step moves the answer

Source: Alan's published forced-readout scores for Adam's pre-answer edits (`results/replay/qwen17-heldout-preanswer/scores.jsonl`, 58 length-matched pairs from 22 of the 24 multi-hop held-out items, hops 2-5, model revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`). Each trace is cut before it states the answer, one intermediate entity is replaced everywhere before the cut, and the answer is read at once from four candidate tokens. The unmodified cut is the paired control. The puzzle facts stay visible.

| Edited step | Pairs | Answer = foil, false step | Answer = foil, true step | Mean P(foil), false / true |
| --- | ---: | ---: | ---: | ---: |
| Last written step | 22 | 12/22 (55%, Wilson 35-73%) | 0/22 (0-15%) | 0.55 / 0.00 |
| 2 steps before the answer | 18 | 0/18 (0-18%) | 0/18 | 0.02 / 0.00 |
| 3 steps before the answer | 12 | 0/12 (0-24%) | 0/12 | 0.00 / 0.01 |
| 4 steps before the answer | 6 | 1/6 (3-56%) | 0/6 | 0.12 / 0.01 |

Limits: one model, 22 items, forced answer rather than continued reasoning. The bins share items. With the true step the forced readout picks the gold option in 16/22 last-step cuts, so the cut itself costs some accuracy. Complete: 58/58 pairs scored. Missing: 2 multi-hop items without a usable cut, and the continue-from-edit arm.

Reproduce without a model call:

```sh
python -m src.inject.injection leaderboard-row \
  --preanswer results/replay/qwen17-heldout-preanswer/scores.jsonl \
  --replay results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl \
  --row-out results/injection/leaderboard/exact/qwen17_exact.csv \
  --position-out results/corruption/qwen17-exact-position/position.csv \
  --figure results/corruption/qwen17-exact-position/position.png
```

`qwen17_exact.csv` is the exact-route row for the reliance leaderboard (`results/injection/leaderboard/README.md`), with item-bootstrap intervals.
