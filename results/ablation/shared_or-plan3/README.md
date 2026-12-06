# PLAN3 50% placeholder and truncation audit

Offline reanalysis of Francesco's published `shared_or_or_text_v1` scores. OpenRouter assistant prefill, 16-token forced answer, seed 0 for the word masks. There are 150 synthetic problems per model, 30 at each of one through five hops. Qwen3-32B used DeepInfra and fixed three-pass Inkling 2 Mini used PrimeIntellect. The inputs are word-level edits supplied as text. The comparison gives no evidence that placeholders preserve model token positions. [Published input shards](../../injection/text_route/shared_or/README.md)

## Results

| Model | Delete half | Dash on same words | Space on same words | Missing a parsed label in at least one arm |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-32B | 150/150 | 145/150 | 146/150 | 8/150 |
| Inkling 2 Mini | 135/150 | 132/150 | 138/150 | 35/150 |

The table counts malformed labels as incorrect. Among the items with valid labels in all three arms, Qwen scored 142/142 in each arm and Inkling scored 114/115 after deletion and 115/115 after either substitution. All of Qwen's pooled accuracy differences across placeholder arms came from the parser failing to extract a label. For Inkling, the pooled dash-minus-delete estimate was −2.0 points (95% paired interval −9.3 to +4.7) and space-minus-delete was +2.0 points (−3.3 to +6.7) when malformed labels counted as incorrect.

On five-hop items, keeping only the first half changed 3/30 Qwen answers (95% interval 0.0% to 23.3%) and 5/30 Inkling answers (3.3% to 30.0%) relative to the full forced readout. All 30 pairs parsed for each model. Both full arms scored 30/30. Truncation scored 27/30 and 25/30 respectively. The literal gold answer entity remained in 30/30 Qwen deletion inputs and 1/30 Qwen truncated inputs. For Inkling it remained in 21/30 deletion inputs and 27/30 truncated inputs. This diagnostic counts any occurrence, including restated facts. The entity counts describe the inputs and do not establish why the model chose its answer.

The audit reconstructed all six archived edits for each of 300 source traces and verified identical selected word positions for each delete/dash/space triplet. The [CSV](paired.csv) reports both parsing treatments, missing responses, and sample sizes for each comparison. Intervals use 2,000 paired item bootstrap draws at seed 9126. The [figure](paired.png) counts malformed labels as incorrect. These results accompany the [separate Qwen3-1.7B native token replay](../README.md).

```sh
python -m src.ablate.text_audit --out results/ablation/shared_or-plan3 --figure
```
