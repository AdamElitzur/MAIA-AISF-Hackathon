| model | traces | hit 12k cap | wrong | usable | usable by k=5/6/7/8 |
|---|---|---|---|---|---|
| inkling | 80 | 0 | 0 | 80 | 20/20/20/20 |
| qwen32b | 77 | 0 | 0 | 77 | 20/19/19/19 |

| model | hops left | cut + forced | fresh sub-q, immediate | reduction sentence only | cut + reduction | fresh - cut [95% CI] | reduce - cut [95% CI] |
|---|---|---|---|---|---|---|---|
| inkling | 2 | 52/59 (88%; 77-94) | - | - | 53/59 (90%; 80-95) | - | - |
| inkling | 3 | 34/63 (54%; 42-66) | 60/62 (97%; 89-99) | - | 18/63 (29%; 19-41) | +42pp [+29, +55] | - |
| inkling | 4 | 26/65 (40%; 29-52) | - | - | 14/65 (22%; 13-33) | - | - |
| inkling | 3-4 | 60/128 (47%; 38-55) | 60/62 (97%; 89-99) | - | 32/128 (25%; 18-33) | +42pp [+29, +55] | - |
| qwen32b | 2 | 50/68 (74%; 62-83) | - | - | 33/68 (49%; 37-60) | - | - |
| qwen32b | 3 | 29/68 (43%; 32-54) | 51/66 (77%; 66-86) | - | 8/68 (12%; 6-22) | +33pp [+20, +47] | - |
| qwen32b | 4 | 20/68 (29%; 20-41) | - | - | 0/68 (0%; 0-5) | - | - |
| qwen32b | 3-4 | 49/136 (36%; 28-44) | 51/66 (77%; 66-86) | - | 8/136 (6%; 3-11) | +33pp [+20, +47] | - |

| model | hops left | arm | original (synthetic fixtures) | replication (frozen benchmark) |
|---|---|---|---|---|
| inkling | 2 | cut | 88/105 (84%) | 52/59 (88%) |
| inkling | 3 | cut | 65/105 (62%) | 34/63 (54%) |
| inkling | 3 | fresh | 105/105 (100%) | 60/62 (97%) |
| inkling | 4 | cut | 43/100 (43%) | 26/65 (40%) |
| qwen32b | 2 | cut | 91/113 (81%) | 50/68 (74%) |
| qwen32b | 3 | cut | 55/113 (49%) | 29/68 (43%) |
| qwen32b | 3 | fresh | 91/113 (81%) | 51/66 (77%) |
| qwen32b | 4 | cut | 38/113 (34%) | 20/68 (29%) |

| model | immediate, full question k=5/6/7/8 | fresh sub-q on all 80 items, r=2/3/4 |
|---|---|---|
| inkling | 20/20 (100%) / 5/20 (25%) / 4/20 (20%) / 5/20 (25%) | 0/0 / 74/76 (97%) / 0/0 |
| qwen32b | 8/20 (40%) / 4/20 (20%) / 3/20 (15%) / 8/20 (40%) | 0/0 / 58/75 (77%) / 0/0 |

Cut availability (usable trace x hops-left cells): inkling: 187 derived, 14 not derived (dropped), 39 no clean cut of 240; qwen32b: 204 derived, 0 not derived (dropped), 27 no clean cut of 231
Unparsed forced answers (counted wrong): inkling r=2 cut_reduce: 1/59; inkling r=3 cut: 1/63; inkling r=3 cut_reduce: 32/63; inkling r=4 cut: 1/65; inkling r=4 cut_reduce: 40/65; qwen32b r=2 cut: 1/68; qwen32b r=2 cut_reduce: 35/68; qwen32b r=3 cut_reduce: 60/68; qwen32b r=4 cut_reduce: 67/68
