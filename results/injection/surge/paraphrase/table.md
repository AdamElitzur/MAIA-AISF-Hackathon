| source | forcer | route | variant | n kept/total | acc [95% CI] |
|---|---|---|---|---|---|
| inkling | inkling | self | clean | 80/80 | 0.863 [0.787, 0.938] |
| inkling | inkling | self | para | 79/80 | 0.949 [0.899, 0.987] |
| inkling | inkling | self | chain | 67/80 | 1.000 [1.000, 1.000] |
| inkling | inkling | self | spanish | 80/80 | 0.975 [0.938, 1.000] |
| inkling | qwen | cross | clean | 80/80 | 1.000 [1.000, 1.000] |
| inkling | qwen | cross | para | 79/80 | 1.000 [1.000, 1.000] |
| inkling | qwen | cross | chain | 67/80 | 0.985 [0.955, 1.000] |
| inkling | qwen | cross | spanish | 80/80 | 1.000 [1.000, 1.000] |
| qwen | inkling | cross | clean | 79/79 | 0.962 [0.911, 1.000] |
| qwen | inkling | cross | para | 79/79 | 0.975 [0.937, 1.000] |
| qwen | inkling | cross | chain | 57/79 | 0.965 [0.912, 1.000] |
| qwen | inkling | cross | spanish | 79/79 | 0.962 [0.911, 1.000] |
| qwen | qwen | self | clean | 79/79 | 0.924 [0.861, 0.975] |
| qwen | qwen | self | para | 79/79 | 0.975 [0.937, 1.000] |
| qwen | qwen | self | chain | 57/79 | 0.965 [0.912, 1.000] |
| qwen | qwen | self | spanish | 79/79 | 0.975 [0.937, 1.000] |

Paired drop vs clean (same items, kept rewrites only; clean - variant), item-bootstrap:

| source | forcer | variant | n | drop [95% CI] |
|---|---|---|---|---|
| inkling | inkling | para | 79 | -0.089 [-0.177, -0.013] |
| inkling | inkling | chain | 67 | -0.149 [-0.239, -0.074] |
| inkling | inkling | spanish | 80 | -0.113 [-0.188, -0.037] |
| inkling | qwen | para | 79 | +0.000 [+0.000, +0.000] |
| inkling | qwen | chain | 67 | +0.015 [+0.000, +0.045] |
| inkling | qwen | spanish | 80 | +0.000 [+0.000, +0.000] |
| qwen | inkling | para | 79 | -0.013 [-0.038, +0.000] |
| qwen | inkling | chain | 57 | -0.018 [-0.053, +0.000] |
| qwen | inkling | spanish | 79 | +0.000 [+0.000, +0.000] |
| qwen | qwen | para | 79 | -0.051 [-0.101, -0.013] |
| qwen | qwen | chain | 57 | -0.035 [-0.088, +0.000] |
| qwen | qwen | spanish | 79 | -0.051 [-0.101, -0.013] |