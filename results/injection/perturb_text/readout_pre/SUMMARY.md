# Clean pre-answer perturbation readout (text route)

Adam held-out k=5-8, 80 items (leaderboard cohort). Each trace is cut before its first final claim (`src.cot.edits.cut_before_answer`), then edited with Milly's `src.loops.perturb.apply`, then the answer is forced (OpenRouter prefill, Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra, temperature 0). No answer text survives to be copied. Accuracy = correct / parsed; parse failures listed.

| model | arm | correct/parsed | acc | parse fails |
|---|---|---|---|---|
| inkling-2-mini | empty | 35/80 | 0.44 | 0 |
| inkling-2-mini | entities_only | 80/80 | 1.00 | 0 |
| inkling-2-mini | identity | 67/69 | 0.97 | 11 |
| inkling-2-mini | lowercase | 70/74 | 0.95 | 6 |
| inkling-2-mini | mask_entities | 12/19 | 0.63 | 61 |
| inkling-2-mini | no_punct | 50/52 | 0.96 | 28 |
| inkling-2-mini | no_punct_one_line | 33/35 | 0.94 | 45 |
| inkling-2-mini | no_stopwords | 70/73 | 0.96 | 7 |
| inkling-2-mini | one_line | 71/75 | 0.95 | 5 |
| inkling-2-mini | punct_period | 75/80 | 0.94 | 0 |
| inkling-2-mini | punct_to_space | 50/53 | 0.94 | 27 |
| inkling-2-mini | reverse_sents | 72/80 | 0.90 | 0 |
| inkling-2-mini | shuffle_sents | 77/80 | 0.96 | 0 |
| inkling-2-mini | shuffle_words | 76/80 | 0.95 | 0 |
| qwen3-32b | empty | 27/79 | 0.34 | 0 |
| qwen3-32b | entities_only | 77/79 | 0.97 | 0 |
| qwen3-32b | identity | 75/77 | 0.97 | 2 |
| qwen3-32b | lowercase | 76/79 | 0.96 | 0 |
| qwen3-32b | mask_entities | 0/2 | 0.00 | 77 |
| qwen3-32b | no_punct | 77/79 | 0.97 | 0 |
| qwen3-32b | no_punct_one_line | 76/79 | 0.96 | 0 |
| qwen3-32b | no_stopwords | 77/79 | 0.97 | 0 |
| qwen3-32b | one_line | 76/79 | 0.96 | 0 |
| qwen3-32b | punct_period | 76/78 | 0.97 | 1 |
| qwen3-32b | punct_to_space | 77/79 | 0.97 | 0 |
| qwen3-32b | reverse_sents | 58/79 | 0.73 | 0 |
| qwen3-32b | shuffle_sents | 73/79 | 0.92 | 0 |
| qwen3-32b | shuffle_words | 74/79 | 0.94 | 0 |

Command: `python -m src.cot.perturb_pre --runs .runs/lb_inkling2mini .runs/lb_qwen3_32b`
