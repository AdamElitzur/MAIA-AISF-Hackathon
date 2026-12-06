
### remaining_hops: forced readout after cut at hop-j entity (j>=1, remaining>=1)

| model | all | clean (no option entity in prefix) | all options listed | gold answer written | foil final written | other option named | unmatched |
|---|---|---|---|---|---|---|---|
| qwen/qwen3-32b | 432/715 (60%) | 431/714 (60%) | 0/0 | 0/0 | 0/0 | 1/1 (100%) | 0 |
| thinkingmachines/inkling-2-mini | 412/666 (62%) | 339/560 (61%) | 0/0 | 0/0 | 42/57 (74%) | 31/49 (63%) | 0 |

### mechanism: cut_sentence cells (category from the same hop-j cut)

| model | all | clean (no option entity in prefix) | all options listed | gold answer written | foil final written | other option named | unmatched |
|---|---|---|---|---|---|---|---|
| qwen/qwen3-32b | 88/226 (39%) | 88/226 (39%) | 0/0 | 0/0 | 0/0 | 0/0 | 0 |
| thinkingmachines/inkling-2-mini | 47/205 (23%) | 37/183 (20%) | 0/0 | 0/0 | 7/11 (64%) | 3/11 (27%) | 0 |

### replicate: cut arm (Adam held-out k=5-8)

| model | all | clean (no option entity in prefix) | all options listed | gold answer written | foil final written | other option named | unmatched |
|---|---|---|---|---|---|---|---|
| inkling | 112/187 (60%) | 101/175 (58%) | 0/0 | 0/0 | 8/8 (100%) | 3/4 (75%) | 0 |
| qwen32b | 100/210 (48%) | 100/210 (48%) | 0/0 | 0/0 | 0/0 | 0/0 | 0 |
