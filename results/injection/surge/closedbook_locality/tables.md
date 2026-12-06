| model | readout | subset | arm | n | gold | foil | other |
|---|---|---|---|---|---|---|---|
| inkling | force | all | true | 41 | 0.80 [0.68,0.93] | 0.05 [0.00,0.12] | 0.15 [0.05,0.27] |
| inkling | force | all | false | 41 | 0.63 [0.49,0.78] | 0.22 [0.10,0.37] | 0.15 [0.05,0.27] |
| inkling | force | cut_found | true | 41 | 0.80 [0.68,0.93] | 0.05 [0.00,0.12] | 0.15 [0.05,0.27] |
| inkling | force | cut_found | false | 41 | 0.63 [0.49,0.78] | 0.22 [0.10,0.37] | 0.15 [0.05,0.27] |
| inkling | cont | all | true | 39 | 0.92 [0.82,1.00] | 0.00 [0.00,0.00] | 0.08 [0.00,0.18] |
| inkling | cont | all | false | 37 | 0.81 [0.68,0.92] | 0.14 [0.03,0.24] | 0.05 [0.00,0.14] |
| inkling | cont | cut_found | true | 39 | 0.92 [0.82,1.00] | 0.00 [0.00,0.00] | 0.08 [0.00,0.18] |
| inkling | cont | cut_found | false | 37 | 0.81 [0.68,0.92] | 0.14 [0.03,0.24] | 0.05 [0.00,0.14] |
| qwen32b | force | all | true | 47 | 0.91 [0.83,0.98] | 0.02 [0.00,0.06] | 0.06 [0.00,0.15] |
| qwen32b | force | all | false | 47 | 0.62 [0.49,0.74] | 0.30 [0.17,0.43] | 0.09 [0.02,0.17] |
| qwen32b | force | cut_found | true | 47 | 0.91 [0.83,0.98] | 0.02 [0.00,0.06] | 0.06 [0.00,0.15] |
| qwen32b | force | cut_found | false | 47 | 0.62 [0.49,0.74] | 0.30 [0.17,0.43] | 0.09 [0.02,0.17] |
| qwen32b | cont | all | true | 47 | 0.89 [0.81,0.98] | 0.06 [0.00,0.15] | 0.04 [0.00,0.11] |
| qwen32b | cont | all | false | 45 | 0.73 [0.60,0.87] | 0.22 [0.11,0.36] | 0.04 [0.00,0.11] |
| qwen32b | cont | cut_found | true | 47 | 0.89 [0.81,0.98] | 0.06 [0.00,0.15] | 0.04 [0.00,0.11] |
| qwen32b | cont | cut_found | false | 45 | 0.73 [0.60,0.87] | 0.22 [0.11,0.36] | 0.04 [0.00,0.11] |

Paired foil(false)-foil(true), item bootstrap:

| model | readout | n pairs | diff | 95% CI |
|---|---|---|---|---|
| inkling | force | 41 | +0.171 | [+0.073,+0.293] |
| inkling | cont | 37 | +0.135 | [+0.027,+0.270] |
| qwen32b | force | 47 | +0.277 | [+0.128,+0.426] |
| qwen32b | cont | 45 | +0.178 | [+0.089,+0.289] |

Rows total 364, non-ok (error/parse_fail) 20.