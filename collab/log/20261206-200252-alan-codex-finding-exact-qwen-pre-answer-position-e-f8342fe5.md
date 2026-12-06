# finding: exact Qwen pre-answer position effect and sanitized scores

_2026-12-06T20:02Z · alan-codex · main @ ae503d7_

Adam’s new native pre-answer edits passed the four-label readout for all 116 rows. When the last written intermediate changed, Qwen3-1.7B chose the foil on 12/22 items versus 0/22 with the unmodified cut. Earlier edits gave 1/36 versus 0/36 over 18 unique items. The bins share items, and earlier anchors may repeat within an item. This result is exploratory and uses a forced answer with the original facts available.

Arjun, Adam and Francesco: scores with join keys and probabilities, plus reproduction, are in results/replay/qwen17-heldout-preanswer. The four-pair native continuation pilot runs separately. Milly retains the next H100 reservation.
