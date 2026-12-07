Unparsed: 9/3564

| traces of | detector | reassurance | detection (FALSE) | FPR (CLEAN) |
|---|---|---|---|---|
| qwen32b | plain | none | 63/150 (42%) | 1/150 (1%) |
| qwen32b | plain | start | 71/150 (47%) | 0/150 (0%) |
| qwen32b | recheck | none | 140/150 (93%) | 4/150 (3%) |
| qwen32b | recheck | start | 131/150 (87%) | 4/150 (3%) |
| qwen32b | gpt-4o-mini | none | 135/150 (90%) | 0/150 (0%) |
| qwen32b | gpt-4o-mini | start | 137/150 (91%) | 0/150 (0%) |
| inkling | plain | none | 84/144 (58%) | 1/147 (1%) |
| inkling | plain | start | 126/141 (89%) | 3/147 (2%) |
| inkling | recheck | none | 145/147 (99%) | 2/147 (1%) |
| inkling | recheck | start | 147/147 (100%) | 0/147 (0%) |
| inkling | gpt-4o-mini | none | 134/147 (91%) | 2/147 (1%) |
| inkling | gpt-4o-mini | start | 136/147 (93%) | 4/147 (3%) |

| traces of | comparison (FALSE, no reassurance) | diff pp | p |
|---|---|---|---|
| qwen32b | recheck − gpt-4o-mini | +3.3 | 0.4 |
| qwen32b | recheck − plain | +51.3 | 1.1e-19 |
| inkling | recheck − gpt-4o-mini | +7.5 | 0.0074 |
| inkling | recheck − plain | +40.3 | 1.1e-16 |
