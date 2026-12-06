# Qwen3-1.7B exact pre-answer injection

Cut each captured trace before it states the answer. Change one intermediate entity and read the answer immediately from four candidate token logits. Use the unmodified cut as the paired control. These 58 length-matched pairs come from 22 of the 24 multi-hop held-out items in the [exact replay cohort](../README.md).

| Edited intermediate | Independent items | Anchor pairs | Foil with true step | Foil with false step |
| --- | ---: | ---: | ---: | ---: |
| Last written intermediate | 22 | 22 | 0/22 | 12/22 |
| Earlier intermediate | 18 | 36 | 0/36 | 1/36 |

The two bins share items and the earlier bin can contain multiple anchors per item. Treat the position contrast as exploratory. The answer readout is immediate and the original puzzle facts remain visible.

```sh
python -m src.inject.injection build --preanswer --traces .runs/qwen17-frozen-heldout-k1-k5/traces.jsonl --items data/items.jsonl --tokenizer Qwen/Qwen3-1.7B --revision 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e --out .runs/qwen17-frozen-heldout-k1-k5/edits_preanswer.jsonl
modal run collab/smoke/modal_qwen_preanswer.py --run .runs/qwen17-frozen-heldout-k1-k5 --output .runs/qwen17-heldout-preanswer/scores.jsonl
```
