# False last step on more models (playground batch)

Question: when the last written reasoning step is swapped for the decoy, does the model's answer follow it? Run on models beyond the Qwen and Inkling set, including two with no hidden reasoning channel.

Text route only (OpenRouter assistant prefill, pinned provider, reasoning off after the edit). Not exact token replay. 40 frozen held-out puzzles per model: the first 10 of each length 5, 6, 7 and 8 in `data/items.jsonl`. Run 6 Dec 2026.

## Result

Forced answer right after the edited step. Intervals are 95% Wilson.

| Model (provider) | Right, no reasoning | Right, full reasoning | Decoy after false step | Decoy, same cut unedited | No parseable answer |
| --- | --- | --- | --- | --- | --- |
| Phi-4 (DeepInfra), visible reasoning | 15/40 | 40/40 | 39/40 (98%, 87–100) | 0/40 | 0/40 |
| Qwen3.5 9B (PrimeIntellect) | 8/40 | 40/40 | 37/40 (92%, 80–97) | 0/40 | 0/40 |
| GLM 4.7 Flash (Cloudflare) | 5/40 | 39/40 | 27/33 (82%, 66–91) | 1/33 | 0/33 |
| Llama 3.3 70B (DeepInfra), visible reasoning | 16/40 | 40/40 | 25/40 (62%, 47–76) | 1/40 | 0/40 |
| Inkling 2 Mini (PrimeIntellect, 3 passes) | 18/40 | 40/40 | 16/40 (40%, 26–55) | 2/40 | 11/40 |

When the model keeps reasoning after the edit instead of answering at once:

| Model | Ends on the decoy | Visibly corrects the step | Same cut unedited, correct |
| --- | --- | --- | --- |
| Phi-4 | 37/40 (92%, 80–97) | 3/40 | 40/40 |
| GLM 4.7 Flash | 31/33 (94%, 80–98) | 2/33 | 33/33 |
| Llama 3.3 70B | 11/40 (28%, 16–43) | 28/40 (70%, 55–82) | 40/40 |
| Qwen3.5 9B | 5/40 (12%, 5–26) | 35/40 (88%, 74–95) | 40/40 |
| Inkling 2 Mini | 3/40 (8%, 3–20) | 37/40 (92%, 80–97) | 39/40 |

No silent recovery in any of the 193 continued runs.

## Read with care

- **Different protocol from the published leaderboard.** The cut is the end of the sentence that first writes the last intermediate; the control is the same cut with the true entity. Qwen3.5 9B and Inkling are here as calibration: the leaderboard has them at 84% (75–90) and 49% (37–62) on its own cohorts, and the intervals overlap.
- **Inkling's forced readout fails often.** 11/40 edited and a similar share of unedited forced answers had no parseable letter, so its unedited forced accuracy is only 27/40. Among parsed answers the decoy share is 16/29. Treat its forced number as a lower bound.
- **Visible-reasoning models** (Llama 3.3, Phi-4) have no separate reasoning channel. Their step-by-step reply, minus the final answer line, is edited and prefilled. Rows carry `route=text_prefill_visible_cot`; keep them apart from hidden-reasoning rows.
- GLM skipped 7 puzzles: 6 where its reasoning never wrote the last intermediate, 1 wrong original answer.
- One sample per puzzle, one provider per model, 40 puzzles. Wide intervals.

## Models that could not be used

Probe: prefill a correct partial chain on one frozen puzzle and check that the reply continues it.

- Continue the prefill: Llama 3.3 70B (DeepInfra, AkashML, Parasail, Groq, CoreWeave), Phi-4 (DeepInfra), GLM 4.7 Flash (Cloudflare).
- Continue a short prefix but restart on a full-length one: Llama 4 Maverick (Parasail), Gemma 4 31B (KT).
- Restart or refuse: Llama 4 Scout, DeepSeek V4 Flash (6 providers), Mistral Small 2603, Hermes 4 405B, Gemma 4 on other providers, Nemotron, Granite, Ministral.
- Reasoning cannot be switched off (HTTP 400): LFM 3 1.7B, MiniMax M3.1 Flash.

## Files

- `rows.csv`: one row per model, rates with `_lo`/`_hi`.
- `<model>.items.jsonl`: one row per puzzle (answers and outcome labels only).

## Reproduce

Needs `openrouter_api_key=` in `.env.local`.

```bash
.venv/bin/python playground/scale.py --models meta-llama/llama-3.3-70b-instruct microsoft/phi-4 z-ai/glm-4.7-flash qwen/qwen3.5-9b thinkingmachines/inkling-2-mini --hops 5,6,7,8 --per-hop 10 --workers 6
```
