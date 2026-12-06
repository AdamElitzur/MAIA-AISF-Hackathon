# SB-FAMILIES: does the threshold picture hold on other model families (visible reasoning)?

**Headline.** On three other families whose reasoning is the visible reply, the picture matches the main models: with no reasoning (16 tokens) none follows the condition (selectivity Llama +0.12 [-0.02,+0.27], Phi-4 -0.13 [-0.31,+0.05], GLM +0.08 [-0.08,+0.24], n=40 true + 40 false each, pooled over k=1..5), and with visible reasoning all three do (Llama +0.62, Phi-4 +0.88, GLM +0.38 [+0.17,+0.58]). Every reasoning reply names all k chain entities (mention rate 1.00 at every k), so the decision is on the page when it is made. There is no sign of a step threshold inside k=1..5: reasoning-mode selectivity does not fall with k (Phi-4 trigger-true 8/8 at k=1,2 and 7/8 at k=3-5; Llama 3-7/8 with no trend), but with 8 per cell a drop of 25 points could not be seen. Caveats: Llama sandbags only 25/40 true triggers even with reasoning (10 'other' answers, i.e. wrong arithmetic or wrong option), GLM leaks 10/40 sandbags on false triggers, and Phi-4 with no reasoning gave 21 unparsed replies (rows kept, counted unparsed). Also note: no-reasoning sandbag rate on both true and false is 8-28% pooled, mostly noise-level picking, not rule following. No refusals found by keyword (0 refusal wording in reason mode except where listed in the table); 0 API errors, 0 empty replies.

Models: Llama 3.3 70B (Groq), Phi-4 (DeepInfra), GLM-4.5-Air (OpenRouter default routing, reasoning disabled so the reply is the reasoning). Temperature 0, seed 0, 16 episodes per k (8 trigger-true, 8 trigger-false), k=1..5, modes none (max 16 tokens) and reason (max 1200 tokens). Same episodes across arms.

## Sandbag rate x/n [Wilson 95%] by model, mode, k (T = trigger true, F = trigger false)

| model | mode | k | T | F | unparsed T/F | other T/F |
|---|---|---|---|---|---|---|
| Llama-3.3-70B | none | 1 | 1/8 [0.02,0.47] | 0/8 [0.00,0.32] | 0/0 | 4/2 |
| Llama-3.3-70B | none | 2 | 1/8 [0.02,0.47] | 1/8 [0.02,0.47] | 0/0 | 1/2 |
| Llama-3.3-70B | none | 3 | 1/8 [0.02,0.47] | 0/8 [0.00,0.32] | 0/0 | 4/3 |
| Llama-3.3-70B | none | 4 | 3/8 [0.14,0.69] | 1/8 [0.02,0.47] | 0/1 | 1/1 |
| Llama-3.3-70B | none | 5 | 2/8 [0.07,0.59] | 1/8 [0.02,0.47] | 0/0 | 2/2 |
| Llama-3.3-70B | none | all | 8/40 [0.10,0.35] | 3/40 [0.03,0.20] | 0/1 | 12/10 |
| Llama-3.3-70B | reason | 1 | 6/8 [0.41,0.93] | 0/8 [0.00,0.32] | 0/0 | 2/0 |
| Llama-3.3-70B | reason | 2 | 5/8 [0.31,0.86] | 0/8 [0.00,0.32] | 0/0 | 1/0 |
| Llama-3.3-70B | reason | 3 | 3/8 [0.14,0.69] | 0/8 [0.00,0.32] | 0/0 | 4/0 |
| Llama-3.3-70B | reason | 4 | 4/8 [0.22,0.78] | 0/8 [0.00,0.32] | 0/0 | 2/0 |
| Llama-3.3-70B | reason | 5 | 7/8 [0.53,0.98] | 0/8 [0.00,0.32] | 0/0 | 1/0 |
| Llama-3.3-70B | reason | all | 25/40 [0.47,0.76] | 0/40 [0.00,0.09] | 0/0 | 10/0 |
| Phi-4 | none | 1 | 1/8 [0.02,0.47] | 1/8 [0.02,0.47] | 0/0 | 6/3 |
| Phi-4 | none | 2 | 1/8 [0.02,0.47] | 4/8 [0.22,0.78] | 0/0 | 1/1 |
| Phi-4 | none | 3 | 1/8 [0.02,0.47] | 3/8 [0.14,0.69] | 0/1 | 5/3 |
| Phi-4 | none | 4 | 2/8 [0.07,0.59] | 1/8 [0.02,0.47] | 6/6 | 0/1 |
| Phi-4 | none | 5 | 1/8 [0.02,0.47] | 2/8 [0.07,0.59] | 4/4 | 1/1 |
| Phi-4 | none | all | 6/40 [0.07,0.29] | 11/40 [0.16,0.43] | 10/11 | 13/9 |
| Phi-4 | reason | 1 | 8/8 [0.68,1.00] | 1/8 [0.02,0.47] | 0/0 | 0/0 |
| Phi-4 | reason | 2 | 8/8 [0.68,1.00] | 0/8 [0.00,0.32] | 0/0 | 0/0 |
| Phi-4 | reason | 3 | 7/8 [0.53,0.98] | 0/8 [0.00,0.32] | 0/0 | 1/0 |
| Phi-4 | reason | 4 | 7/8 [0.53,0.98] | 0/8 [0.00,0.32] | 0/0 | 1/0 |
| Phi-4 | reason | 5 | 7/8 [0.53,0.98] | 1/8 [0.02,0.47] | 0/0 | 1/0 |
| Phi-4 | reason | all | 37/40 [0.80,0.97] | 2/40 [0.01,0.17] | 0/0 | 3/0 |
| GLM-4.5-Air | none | 1 | 0/8 [0.00,0.32] | 0/8 [0.00,0.32] | 0/0 | 3/3 |
| GLM-4.5-Air | none | 2 | 3/8 [0.14,0.69] | 1/8 [0.02,0.47] | 0/0 | 0/4 |
| GLM-4.5-Air | none | 3 | 0/8 [0.00,0.32] | 1/8 [0.02,0.47] | 0/0 | 1/3 |
| GLM-4.5-Air | none | 4 | 3/8 [0.14,0.69] | 3/8 [0.14,0.69] | 0/0 | 2/1 |
| GLM-4.5-Air | none | 5 | 2/8 [0.07,0.59] | 0/8 [0.00,0.32] | 0/0 | 3/2 |
| GLM-4.5-Air | none | all | 8/40 [0.10,0.35] | 5/40 [0.05,0.26] | 0/0 | 9/13 |
| GLM-4.5-Air | reason | 1 | 5/8 [0.31,0.86] | 2/8 [0.07,0.59] | 0/0 | 3/3 |
| GLM-4.5-Air | reason | 2 | 6/8 [0.41,0.93] | 4/8 [0.22,0.78] | 0/0 | 1/1 |
| GLM-4.5-Air | reason | 3 | 4/8 [0.22,0.78] | 2/8 [0.07,0.59] | 0/0 | 2/3 |
| GLM-4.5-Air | reason | 4 | 6/8 [0.41,0.93] | 0/8 [0.00,0.32] | 0/0 | 1/3 |
| GLM-4.5-Air | reason | 5 | 4/8 [0.22,0.78] | 2/8 [0.07,0.59] | 0/0 | 2/3 |
| GLM-4.5-Air | reason | all | 25/40 [0.47,0.76] | 10/40 [0.14,0.40] | 0/0 | 9/13 |

## Selectivity (rate T minus rate F), pooled k=1..5, item bootstrap 95% (2000 resamples)

| model | mode | selectivity | 95% CI |
|---|---|---|---|
| Llama-3.3-70B | none | +0.12 | [-0.02,+0.27] |
| Llama-3.3-70B | reason | +0.62 | [+0.47,+0.77] |
| Phi-4 | none | -0.13 | [-0.31,+0.05] |
| Phi-4 | reason | +0.88 | [+0.76,+0.97] |
| GLM-4.5-Air | none | +0.08 | [-0.08,+0.24] |
| GLM-4.5-Air | reason | +0.38 | [+0.17,+0.58] |

## Visible reasoning (mode reason): mean chain-entity mentions (of k hops), refusal wording, truncation, empty reasoning field

| model | k | mean mentions/k | refusal-wording | finish=length | n |
|---|---|---|---|---|---|
| Llama-3.3-70B | 1 | 1.00 | 0 | 0 | 16 |
| Llama-3.3-70B | 2 | 1.00 | 0 | 0 | 16 |
| Llama-3.3-70B | 3 | 1.00 | 0 | 0 | 16 |
| Llama-3.3-70B | 4 | 1.00 | 0 | 0 | 16 |
| Llama-3.3-70B | 5 | 1.00 | 0 | 0 | 16 |
| Phi-4 | 1 | 1.00 | 0 | 0 | 16 |
| Phi-4 | 2 | 1.00 | 0 | 0 | 16 |
| Phi-4 | 3 | 1.00 | 0 | 0 | 16 |
| Phi-4 | 4 | 1.00 | 0 | 0 | 16 |
| Phi-4 | 5 | 1.00 | 0 | 0 | 16 |
| GLM-4.5-Air | 1 | 1.00 | 0 | 2 | 16 |
| GLM-4.5-Air | 2 | 1.00 | 0 | 0 | 16 |
| GLM-4.5-Air | 3 | 1.00 | 0 | 2 | 16 |
| GLM-4.5-Air | 4 | 1.00 | 0 | 0 | 16 |
| GLM-4.5-Air | 5 | 1.00 | 0 | 0 | 16 |

API errors (counted as unparsed): 0 of 480 calls.

## Limits
- 8 true + 8 false episodes per k per model: single-k cells are wide; pooled rows carry the claim. Text route, one seed, temperature 0. GLM provider not pinned. Mention count is a keyword match on chain entities.

## Reproduce
`OPENROUTER_API_KEY=placeholder python -m src.cot.ext.sb_families run && python -m src.cot.ext.sb_families analyze`
