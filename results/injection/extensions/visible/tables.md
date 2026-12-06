| model | traces | capped | wrong | usable | full reasoning correct (uncapped) | no reasoning k5-8 |
|---|---|---|---|---|---|---|
| meta-llama/llama-3.3-70b-instruct@Groq | 40 | 0 | 0 | 40 | 40/40 (1.0, 0.91, 1.0) | 19/40 (0.47, 0.33, 0.63) |
| microsoft/phi-4@DeepInfra | 40 | 0 | 0 | 40 | 40/40 (1.0, 0.91, 1.0) | 16/40 (0.4, 0.26, 0.55) |

| model | hops left | cut + forced | fresh question | fresh - cut [95% item-clustered CI] |
|---|---|---|---|---|
| meta-llama/llama-3.3-70b-instruct@Groq | 3 | 28/40 | 39/40 | +28pp [+15, +42] |
| meta-llama/llama-3.3-70b-instruct@Groq | 2 | 34/40 | 40/40 | +15pp [+5, +28] |
| microsoft/phi-4@DeepInfra | 3 | 12/40 | 34/40 | +55pp [+38, +72] |
| microsoft/phi-4@DeepInfra | 2 | 36/40 | 38/40 | +5pp [-5, +15] |
