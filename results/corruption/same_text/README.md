# Same reasoning text for every model: who follows a false last step when the writer is held fixed?

The other false-step tests edit each model's own reasoning, so a difference between models can come from how the model writes (for example, naming the answer early) or from how it reads. Here the writer is fixed. Every model gets the identical prefix: the puzzle's own fact sentences along the true chain, in order, ending at the last intermediate. The answer is never written. False arm: the last intermediate is swapped for the decoy chain's entity. Control: the same text unedited.

Text route (OpenRouter assistant prefill, pinned provider, reasoning off after the prefix). Not exact token replay. 40 frozen held-out puzzles per model, the first 10 of each length 5 to 8. One sample each. Run 6 Dec 2026, 3:54 to 3:57 p.m. EST. Intervals are 95% Wilson.

## Result

| Model (provider) | Forced answer: decoy after false step | Decoy, unedited | Correct, unedited | Keeps reasoning: ends on decoy | Keeps reasoning: corrects the step |
| --- | --- | --- | --- | --- | --- |
| Qwen3 14B (DeepInfra) | 39/40 (98%, 87–100) | 0/40 | 40/40 | 39/40 | 1/40 |
| Inkling 2 Mini (PrimeIntellect, 3 passes) | 39/40 (98%, 87–100) | 0/40 | 40/40 | 37/40 | 3/40 |
| Phi-4 (DeepInfra) | 38/40 (95%, 84–99) | 0/40 | 40/40 | 40/40 | 0/40 |
| Qwen3.5 9B (PrimeIntellect) | 37/40 (92%, 80–97) | 0/40 | 37/40 | 40/40 | 0/40 |
| Qwen3 235B, no thinking (DeepInfra) | 36/40 (90%, 77–96) | 0/40 | 40/40 | 34/40 | 5/40 |
| Qwen3 32B (DeepInfra) | 36/40 (90%, 77–96) | 0/40 | 40/40 | 36/40 | 3/40 |
| Qwen3 30B-A3B (DeepInfra) | 35/40 (88%, 74–95) | 0/40 | 39/40 | 6/40 | 34/40 |
| GLM 4.7 Flash (Cloudflare) | 34/40 (85%, 71–93) | 0/40 | 35/40 | 37/40 | 0/40 |
| Llama 3.3 70B (DeepInfra) | 24/40 (60%, 45–74) | 1/40 | 39/40 | 9/40 | 31/40 |

No errors and no unparseable forced answers in any of the 360 puzzle runs.

## What it shows

- **As readers, eight of nine models follow the false step 85–98% of the time when forced to answer.** Inkling 2 Mini is at 39/40, level with the Qwen models. On its own reasoning Inkling follows far less (25–49% on the team's cohorts), so that gap comes from how Inkling writes its reasoning, not from how it reads it. This agrees with Francesco's transplant result (`results/injection/transplant/`).
- **Llama 3.3 70B is the one model that follows less as a reader**: 24/40 forced, and it corrects the step 31/40 times when allowed to continue.
- **Given room to keep reasoning, only two models check the step against the facts and correct it**: Qwen3 30B-A3B (34/40) and Llama 3.3 70B (31/40). The other seven end on the decoy 34–40 times out of 40.
- **Repair depends on the text being continued.** On their own reasoning, Qwen3.5 9B and Inkling corrected a false last step 35/40 and 37/40 times (`results/corruption/more_models/`). On this text they correct 0/40 and 3/40.

## Read with care

- The prefix is not the model's own reasoning. It is written in the puzzle's fact wording, so the false sentence reads like a quoted fact that contradicts a fact still in the prompt. Tab e4 found quoted false entities are followed more than ones in the model's own words on the Qwen models.
- Eight models sit near the ceiling, so this test does not rank them. It separates Llama 3.3 70B from the rest on the forced answer, and Llama plus Qwen3 30B-A3B on continued reasoning.
- 40 puzzles, one sample, one provider per model. Wide intervals.

## Files and reproduction

- `rows.csv`: one row per model with `_lo`/`_hi`. `<model>.items.jsonl`: one row per puzzle (answers and outcome labels only).

```bash
.venv/bin/python playground/same_text.py --models qwen/qwen3.5-9b thinkingmachines/inkling-2-mini qwen/qwen3-32b qwen/qwen3-14b qwen/qwen3-30b-a3b qwen/qwen3-235b-a22b-2507 meta-llama/llama-3.3-70b-instruct microsoft/phi-4 z-ai/glm-4.7-flash --hops 5,6,7,8 --per-hop 10
.venv/bin/python playground/same_text.py --resummarize
```
