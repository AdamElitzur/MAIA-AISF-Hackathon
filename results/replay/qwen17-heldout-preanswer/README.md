# Qwen3-1.7B exact pre-answer forced readout

Cut each captured trace before it states the answer. Replace the selected intermediate with a length-matched foil throughout the pre-answer text, then read the answer immediately from four candidate token logits. Use the unmodified cut as the paired control. These 58 length-matched pairs come from 22 of the 24 multi-hop held-out items in the [exact replay cohort](../README.md).

| Edited intermediate | Independent items | Anchor pairs | Foil with true step | Foil with false step |
| --- | ---: | ---: | ---: | ---: |
| Last written intermediate | 22 | 22 | 0/22 | 12/22 |
| Earlier intermediate | 18 | 36 | 0/36 | 1/36 |

The table reports **foil-choice rates**, not overall accuracy. On last-step pairs, the true control was gold on 16/22 and the false edit was gold on 5/22, foil on 12/22, and another label on 5/22. The earlier bin has 36 pairs over 18 items; all 18 items also occur in the last-step bin, so the bins are not independent. Treat the position contrast as exploratory.

The intended foil answer was already present in four unedited cuts (three last-step, one earlier); none of those four false-edit readouts selected the foil. The original puzzle facts stay visible. This is an immediate forced A–D readout, not a generated continuation or a measure of natural follow behavior.

Rebuild the figure with `python writeup/plot_preanswer.py`.

```sh
python -m src.inject.injection build --preanswer --traces .runs/qwen17-frozen-heldout-k1-k5/traces.jsonl --items data/items.jsonl --tokenizer Qwen/Qwen3-1.7B --revision 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e --out .runs/qwen17-frozen-heldout-k1-k5/edits_preanswer.jsonl
modal run collab/smoke/modal_qwen_preanswer.py --run .runs/qwen17-frozen-heldout-k1-k5 --output .runs/qwen17-heldout-preanswer/scores.jsonl
```
