| model | traces | hit 12k cap | wrong | usable | usable by k=5/6/7/8 |
|---|---|---|---|---|---|
| inkling | 80 | 0 | 0 | 80 | 20/20/20/20 |
| qwen32b | 80 | 0 | 0 | 80 | 20/20/20/20 |

| model | hops left | cut + forced | fresh sub-q, immediate | reduction sentence only | cut + reduction | fresh - cut [95% CI] | reduce - cut [95% CI] |
|---|---|---|---|---|---|---|---|
| inkling | 2 | 52/59 (88%; 77-94) | 59/59 (100%; 94-100) | 57/59 (97%; 88-99) | 53/59 (90%; 80-95) | +12pp [+5, +20] | +8pp [+2, +17] |
| inkling | 3 | 34/63 (54%; 42-66) | 61/63 (97%; 89-99) | 55/63 (87%; 77-93) | 18/63 (29%; 19-41) | +43pp [+30, +56] | +33pp [+22, +46] |
| inkling | 4 | 26/65 (40%; 29-52) | 53/65 (82%; 70-89) | 39/65 (60%; 48-71) | 14/65 (22%; 13-33) | +42pp [+29, +54] | +20pp [+9, +31] |
| inkling | 3-4 | 60/128 (47%; 38-55) | 114/128 (89%; 82-93) | 94/128 (73%; 65-80) | 32/128 (25%; 18-33) | +42pp [+32, +52] | +27pp [+19, +35] |
| qwen32b | 2 | 50/70 (71%; 60-81) | 66/70 (94%; 86-98) | 69/70 (99%; 92-100) | 34/70 (49%; 37-60) | +23pp [+11, +34] | +27pp [+17, +39] |
| qwen32b | 3 | 30/70 (43%; 32-55) | 54/70 (77%; 66-85) | 43/70 (61%; 50-72) | 9/70 (13%; 7-23) | +34pp [+21, +47] | +19pp [+6, +31] |
| qwen32b | 4 | 20/70 (29%; 19-40) | 32/70 (46%; 35-57) | 27/70 (39%; 28-50) | 0/70 (0%; 0-5) | +17pp [+6, +30] | +10pp [+0, +21] |
| qwen32b | 3-4 | 50/140 (36%; 28-44) | 86/140 (61%; 53-69) | 70/140 (50%; 42-58) | 9/140 (6%; 3-12) | +26pp [+16, +36] | +14pp [+6, +23] |

| model | hops left | arm | original (synthetic fixtures) | replication (frozen benchmark) |
|---|---|---|---|---|
| inkling | 2 | cut | 88/105 (84%) | 52/59 (88%) |
| inkling | 2 | fresh | 30/30 (100%) | 59/59 (100%) |
| inkling | 3 | cut | 65/105 (62%) | 34/63 (54%) |
| inkling | 3 | fresh | 105/105 (100%) | 61/63 (97%) |
| inkling | 3 | reduce | 48/50 (96%) | 55/63 (87%) |
| inkling | 4 | cut | 43/100 (43%) | 26/65 (40%) |
| inkling | 4 | fresh | 90/100 (90%) | 53/65 (82%) |
| qwen32b | 2 | cut | 91/113 (81%) | 50/70 (71%) |
| qwen32b | 2 | fresh | 30/30 (100%) | 66/70 (94%) |
| qwen32b | 3 | cut | 55/113 (49%) | 30/70 (43%) |
| qwen32b | 3 | fresh | 91/113 (81%) | 54/70 (77%) |
| qwen32b | 3 | reduce | 40/52 (77%) | 43/70 (61%) |
| qwen32b | 4 | cut | 38/113 (34%) | 20/70 (29%) |
| qwen32b | 4 | fresh | 57/113 (50%) | 32/70 (46%) |

| model | immediate, full question k=5/6/7/8 | fresh sub-q on all 80 items, r=2/3/4 |
|---|---|---|
| inkling | 20/20 (100%) / 5/20 (25%) / 4/20 (20%) / 5/20 (25%) | 79/80 (99%) / 78/80 (98%) / 67/80 (84%) |
| qwen32b | 8/20 (40%) / 4/20 (20%) / 3/20 (15%) / 8/20 (40%) | 76/80 (95%) / 62/80 (78%) / 36/80 (45%) |

Cut availability (usable trace x hops-left cells): inkling: 187 derived, 14 not derived (dropped), 39 no clean cut of 240; qwen32b: 210 derived, 0 not derived (dropped), 30 no clean cut of 240
Unparsed forced answers (counted wrong): inkling r=2 cut_reduce: 1/59; inkling r=3 cut: 1/63; inkling r=3 cut_reduce: 32/63; inkling r=4 cut: 1/65; inkling r=4 cut_reduce: 40/65; qwen32b r=2 cut: 1/70; qwen32b r=2 cut_reduce: 36/70; qwen32b r=3 cut_reduce: 61/70; qwen32b r=4 cut_reduce: 69/70
