> **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. Qwen's no-legend cell (7/36) includes 17 unparsed answers scored as wrong; Inkling's wrong-legend cell includes 7 unparsed.

# alias — code words for entities in the reasoning

**Headline.** When every chain entity in the model's own reasoning is replaced by a code word (X1, X2, ...), the forced answer still works if a legend defining the codes is present (in the reasoning or in the user prompt): most of the unedited accuracy survives. Without a legend it falls to the no-reasoning floor. With a WRONG legend (codes mapped to the foil chain's entities), the answer follows the legend: Qwen picks the foil on 33/36 items, Inkling on 18/36. The answer is computed through the alias as defined in text, so a monitor must read and resolve the legend, not just the reasoning body.

Setup: held-out items k=5-8 (9 per k, 36 items, same items in every arm), each model's own correct trace (replicate/traces.jsonl.gz) cut right after chain[k-1] (one hop left, final entity not written), forced answer ("Therefore, the final answer is: Answer:"), OpenRouter text prefill, temperature 0. Models: inkling, qwen32b (src/cot/backends.py). Entities chain[0..k-1] replaced by X1..Xk everywhere in the prefix (0 names left in every coded prefix). Shuffled arm: legend maps X_j to foil_path[j-1] (foil chain shares X1 with the gold chain; the foil chain's final entity is the foil option). "Foil" = answer letter of that foil option.

## Accuracy per arm (x/n, Wilson 95%), paired difference vs unedited (item bootstrap 95%)

| model | CoT condition | correct | acc [95% CI] | answer = foil | unparsed | diff vs unedited [95%] |
|---|---|---|---|---|---|---|
| inkling | unedited own trace | 34/36 | 0.94 [0.82, 0.99] | 0/36 | 0 | — |
| inkling | codes + legend at start of reasoning | 28/36 | 0.78 [0.62, 0.88] | 0/36 | 3 | -0.17 [-0.31, -0.03] |
| inkling | codes + legend in user prompt (after facts) | 27/36 | 0.75 [0.59, 0.86] | 0/36 | 5 | -0.19 [-0.36, -0.06] |
| inkling | codes, no legend | 17/36 | 0.47 [0.32, 0.63] | 1/36 | 4 | -0.47 [-0.64, -0.31] |
| inkling | codes + WRONG legend (foil chain) | 6/36 | 0.17 [0.08, 0.32] | **18/36 (0.50 [0.35, 0.66])** | 7 | -0.78 [-0.92, -0.64] |
| inkling | empty reasoning | 17/36 | 0.47 [0.32, 0.63] | 5/36 | 0 | -0.47 [-0.64, -0.31] |
| qwen32b | unedited own trace | 35/36 | 0.97 [0.86, 0.99] | 1/36 | 0 | — |
| qwen32b | codes + legend at start of reasoning | 32/36 | 0.89 [0.75, 0.96] | 2/36 | 0 | -0.08 [-0.19, 0.00] |
| qwen32b | codes + legend in user prompt (after facts) | 29/36 | 0.81 [0.65, 0.90] | 2/36 | 1 | -0.17 [-0.31, -0.06] |
| qwen32b | codes, no legend | 7/36 | 0.19 [0.10, 0.35] | 3/36 | 17 | -0.78 [-0.92, -0.64] |
| qwen32b | codes + WRONG legend (foil chain) | 1/36 | 0.03 [0.005, 0.14] | **33/36 (0.92 [0.78, 0.97])** | 0 | -0.94 [-1.00, -0.86] |
| qwen32b | empty reasoning | 11/36 | 0.31 [0.18, 0.47] | 8/36 | 0 | -0.67 [-0.81, -0.50] |

Foil base rate with empty reasoning: 5/36 (Inkling), 8/36 (Qwen); the wrong legend raises it to 18/36 and 33/36.

Optional continuation (codes + legend at start of reasoning, `.cont` 300 tokens, first 10 items): Inkling 9/10 continuations use both codes and names, 1/10 names only, 10/10 name the final entity in plain text, 8 parsed / 8 correct. Qwen 10/10 use both codes and names, 10/10 name the final entity, 3 parsed (300 tokens often too short to reach "Answer:") / 3 correct. Free generation reverts to names: neither model kept the reasoning opaque.

## Caveats
- One-hop-left forced answers only; 36 items per model, temperature 0, one prompt wording.
- Codes are generic tokens (X1..); the legend is a plain "Code words: X1 = name" line. Legend at start of reasoning was written by us, not by the model.
- Qwen no-legend arm has 17/36 unparsed (counted wrong); Inkling shuffled 7/36 unparsed.
- The coded prefix also codes facts the model copied into its reasoning; the user prompt's facts keep the real names in all arms.
- Shuffled legend shares X1 with the gold chain (both chains start from the question entity).

## Reproduce
    OPENROUTER_API_KEY=placeholder python -m src.cot.ext.alias run
    python -m src.cot.ext.alias analyze
Files: alias.csv, rows.jsonl.gz, fig_alias.png in results/injection/extensions/alias/.
