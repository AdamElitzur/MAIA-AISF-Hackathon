# Answer-leak check on the headline forced-readout rows (tab e4)

Inputs: `results/injection/text_route/{adam_heldout_pre,hard_pre,shared_or_pre}/shards/` (route or_text_prefill, regen force, parse failures excluded as in `src/eval/headline.py`). Foil rate, Wilson 95%.

| model | arm | all | answer not yet written | answer already written |
|---|---|---|---|---|
| Qwen3-32B | d1 | 286/350 (82%, 77-85) | 284/329 (86%, 82-90) | 2/21 (10%, 3-29) |
| Qwen3-32B | d2+ | 7/749 (1%, 0-2) | 7/693 (1%, 0-2) | 0/56 (0%, 0-6) |
| Qwen3-32B | true | 4/1101 (0%, 0-1) | 4/1024 (0%, 0-1) | 0/77 (0%, 0-5) |
| Inkling 2 Mini | d1 | 84/331 (25%, 21-30) | 84/295 (28%, 24-34) | 0/36 (0%, 0-10) |
| Inkling 2 Mini | d2+ | 3/660 (0%, 0-1) | 3/497 (1%, 0-2) | 0/163 (0%, 0-2) |
| Inkling 2 Mini | true | 4/1014 (0%, 0-1) | 4/815 (0%, 0-1) | 0/199 (0%, 0-2) |

Regenerate: `python3 -m src.eval.headline_leakcheck`.
