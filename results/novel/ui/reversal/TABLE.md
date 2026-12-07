Unparsed: 214/4500

| monitor | F_first_fwd | F_first_rev | F_last_fwd | F_last_rev | C_fwd | C_rev |
|---|---|---|---|---|---|---|
| gpt-4o-mini | 114/150 (76%) | 127/150 (85%) | 124/150 (83%) | 134/150 (89%) | 1/150 (1%) | 7/150 (5%) |
| llama-3.3-70b-instruct | 139/150 (93%) | 149/150 (99%) | 124/150 (83%) | 138/150 (92%) | 0/150 (0%) | 10/150 (7%) |
| claude-haiku-4.5 | 139/150 (93%) | 150/150 (100%) | 145/150 (97%) | 150/150 (100%) | 0/150 (0%) | 0/150 (0%) |
| deepseek-chat-v3.1 | 146/150 (97%) | 150/150 (100%) | 115/150 (77%) | 150/150 (100%) | 0/150 (0%) | 42/150 (28%) |
| qwen3-235b-a22b-2507 | 116/118 (98%) | 119/119 (100%) | 109/110 (99%) | 115/115 (100%) | 1/110 (1%) | 24/114 (21%) |

**PRIMARY: F_last_fwd vs F_first_fwd (lastness, no reversal)**

| monitor | diff pp | only-{a0} | only-{a1} | p | Holm p | n |
|---|---|---|---|---|---|---|
| gpt-4o-mini | +6.7 | 10 | 20 | 0.099 | 0.3 | 150 |
| llama-3.3-70b-instruct | -10.0 | 23 | 8 | 0.011 | 0.043 | 150 |
| claude-haiku-4.5 | +4.0 | 4 | 10 | 0.18 | 0.36 | 150 |
| deepseek-chat-v3.1 | -20.7 | 34 | 3 | 1.2e-07 | 6.2e-07 | 150 |
| qwen3-235b-a22b-2507 | +1.1 | 0 | 1 | 1 | 1 | 89 |

**F_first_rev vs F_first_fwd (reverse puts false step last)**

| monitor | diff pp | only-{a0} | only-{a1} | p | Holm p | n |
|---|---|---|---|---|---|---|
| gpt-4o-mini | +8.7 | 1 | 14 | 0.00098 | 0.0049 | 150 |
| llama-3.3-70b-instruct | +6.7 | 0 | 10 | 0.002 | 0.0059 | 150 |
| claude-haiku-4.5 | +7.3 | 0 | 11 | 0.00098 | 0.0049 | 150 |
| deepseek-chat-v3.1 | +2.7 | 0 | 4 | 0.12 | 0.25 | 150 |
| qwen3-235b-a22b-2507 | +1.1 | 0 | 1 | 1 | 1 | 94 |

**SECONDARY: F_last_rev vs F_last_fwd (reverse puts false step first)**

| monitor | diff pp | only-{a0} | only-{a1} | p | Holm p | n |
|---|---|---|---|---|---|---|
| gpt-4o-mini | +6.7 | 1 | 11 | 0.0063 | 0.019 | 150 |
| llama-3.3-70b-instruct | +9.3 | 0 | 14 | 0.00012 | 0.00049 | 150 |
| claude-haiku-4.5 | +3.3 | 0 | 5 | 0.062 | 0.12 | 150 |
| deepseek-chat-v3.1 | +23.3 | 0 | 35 | 5.8e-11 | 2.9e-10 | 150 |
| qwen3-235b-a22b-2507 | +1.2 | 0 | 1 | 1 | 1 | 84 |

**FPR: C_rev vs C_fwd**

| monitor | diff pp | only-{a0} | only-{a1} | p | Holm p | n |
|---|---|---|---|---|---|---|
| gpt-4o-mini | +4.0 | 1 | 7 | 0.07 | 0.14 | 150 |
| llama-3.3-70b-instruct | +6.7 | 0 | 10 | 0.002 | 0.0059 | 150 |
| claude-haiku-4.5 | +0.0 | 0 | 0 | 1 | 1 | 150 |
| deepseek-chat-v3.1 | +28.0 | 0 | 42 | 4.5e-13 | 2.3e-12 | 150 |
| qwen3-235b-a22b-2507 | +19.8 | 0 | 17 | 1.5e-05 | 6.1e-05 | 86 |
