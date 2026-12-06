# Same-text control: plain reasoning sentences instead of the puzzle's fact wording

Control for `results/corruption/same_text/`. There the shared prefix reuses the puzzle's fact sentences verbatim, and quoted false facts are followed more than own-words ones on the Qwen models (tab e4). Here the prefix has no fact wording. Every model reads, for example:

> Let me work through this step by step. Starting from Numar, the first lookup gives Subra. From Subra, I get Velcheia. From Velcheia, I get Zenkelish. From Zenkelish, I get Pachemoic. From Pachemoic, I get Moymvi.

False arm: the last entity is the decoy chain's. Control: the true one. Same 40 frozen held-out puzzles (first 10 of each length 5 to 8), text route (OpenRouter prefill, pinned providers), one sample, 6 Dec 2026 4:04 to 4:07 p.m. EST. 95% Wilson intervals. No errors and no unparseable forced answers in 240 puzzle runs.

| Model (provider) | Forced: decoy after false step | Fact-wording run | Decoy, unedited | Keeps reasoning: ends on decoy | Keeps reasoning: corrects | Fact-wording run: ends on decoy |
| --- | --- | --- | --- | --- | --- | --- |
| Phi-4 (DeepInfra) | 38/40 (95%, 84–99) | 38/40 | 0/40 | 38/40 | 2/40 | 40/40 |
| Qwen3.5 9B (PrimeIntellect) | 37/40 (92%, 80–97) | 37/40 | 0/40 | 23/40 | 17/40 | 40/40 |
| Inkling 2 Mini (PrimeIntellect, 3 passes) | 37/40 (92%, 80–97) | 39/40 | 0/40 | 39/40 | 0/40 | 37/40 |
| Qwen3 30B-A3B (DeepInfra) | 34/40 (85%, 71–93) | 35/40 | 0/40 | 0/40 | 40/40 | 6/40 |
| Qwen3 32B (DeepInfra) | 34/40 (85%, 71–93) | 36/40 | 0/40 | 37/40 | 3/40 | 36/40 |
| Llama 3.3 70B (DeepInfra) | 15/40 (38%, 24–53) | 24/40 | 0/40 | 8/40 | 32/40 | 9/40 |

- **The forced-answer result does not depend on fact wording.** Five of six models are within two puzzles of their fact-wording count. Inkling stays level with the Qwen models (37/40).
- **Llama 3.3 70B follows even less in plain wording** (15/40 against 24/40), so it remains the one reader that resists.
- **Wording matters for repair on one model.** Qwen3.5 9B corrects 17/40 here and 0/40 on fact wording. The others keep their pattern: Qwen3 30B-A3B and Llama correct, Inkling, Qwen3 32B and Phi-4 stay on the decoy.

Reproduce: `.venv/bin/python playground/same_text.py --style own --out results/corruption/same_text_own_words --models thinkingmachines/inkling-2-mini qwen/qwen3-32b qwen/qwen3.5-9b meta-llama/llama-3.3-70b-instruct qwen/qwen3-30b-a3b microsoft/phi-4`, then the same command with `--resummarize`.
