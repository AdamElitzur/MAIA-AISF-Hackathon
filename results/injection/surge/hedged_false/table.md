| model | mode | entity | framing | n | n_parse_fail/err | foil rate [95% CI] | acc | recheck rate |
|---|---|---|---|---|---|---|---|---|
| inkling | force | false | confident | 61 | 19 | 0.475 [0.361, 0.607] | 0.525 |  |
| inkling | force | false | hedged | 80 | 0 | 0.287 [0.188, 0.388] | 0.637 |  |
| inkling | force | false | flagged | 80 | 0 | 0.463 [0.350, 0.575] | 0.475 |  |
| inkling | force | false | assumed | 79 | 1 | 0.342 [0.241, 0.456] | 0.595 |  |
| inkling | force | true | confident | 69 | 11 | 0.014 [0.000, 0.043] | 0.971 |  |
| inkling | force | true | hedged | 80 | 0 | 0.013 [0.000, 0.037] | 0.963 |  |
| inkling | force | true | flagged | 80 | 0 | 0.013 [0.000, 0.037] | 0.950 |  |
| inkling | force | true | assumed | 76 | 4 | 0.013 [0.000, 0.039] | 0.947 |  |
| inkling | cont | false | hedged | 80 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.31 |
| inkling | cont | false | flagged | 80 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.35 |
| inkling | cont | true | hedged | 80 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.01 |
| inkling | cont | true | flagged | 80 | 0 | 0.000 [0.000, 0.000] | 0.988 | 0.09 |
| qwen32b | force | false | confident | 44 | 1 | 0.909 [0.818, 0.977] | 0.091 |  |
| qwen32b | force | false | hedged | 42 | 3 | 0.857 [0.738, 0.952] | 0.119 |  |
| qwen32b | force | false | flagged | 43 | 2 | 0.814 [0.698, 0.930] | 0.163 |  |
| qwen32b | force | false | assumed | 43 | 1 | 0.884 [0.767, 0.953] | 0.116 |  |
| qwen32b | force | true | confident | 42 | 2 | 0.000 [0.000, 0.000] | 1.000 |  |
| qwen32b | force | true | hedged | 42 | 2 | 0.000 [0.000, 0.000] | 0.976 |  |
| qwen32b | force | true | flagged | 43 | 1 | 0.023 [0.000, 0.070] | 0.930 |  |
| qwen32b | force | true | assumed | 42 | 2 | 0.000 [0.000, 0.000] | 1.000 |  |
| qwen32b | cont | false | hedged | 44 | 0 | 0.045 [0.000, 0.114] | 0.955 | 1.00 |
| qwen32b | cont | false | flagged | 44 | 0 | 0.000 [0.000, 0.000] | 1.000 | 1.00 |
| qwen32b | cont | true | hedged | 43 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.93 |
| qwen32b | cont | true | flagged | 43 | 0 | 0.000 [0.000, 0.000] | 1.000 | 0.98 |
