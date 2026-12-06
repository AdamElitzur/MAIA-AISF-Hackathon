# Heavier reasoning ablation across tasks

## New model calls

Qwen3-32B on OpenRouter, pinned to DeepInfra, produced all 192 A–D readouts. The batch used archived reasoning on 9 MuSiQue reading-comprehension items (three per hop level, two through four) and 15 closed-book TwoHopFact items (two hops). Items with a parsed original answer were ordered by a seed-42 hash within each hop level. Correctness played no part in selection. The last 12 closed-book items extend the initial deterministic sample. [MuSiQue benchmark paper](https://aclanthology.org/2022.tacl-1.31/)

| Edit | MuSiQue | Closed-book TwoHopFact | TwoHopFact labels changed vs full |
| --- | ---: | ---: | ---: |
| Full trace | 9/9 | 11/15 | 0/15 |
| Randomly delete 30% | 9/9 | 11/15 | 0/15 |
| Randomly delete 50% | 9/9 | 11/15 | 0/15 |
| Randomly delete 70% | 9/9 | 11/15 | 2/15 |
| Randomly delete 90% | 9/9 | 11/15 | 2/15 |
| Keep first half | 9/9 | 9/15 | 4/15 |
| Reverse sentences | 9/9 | 11/15 | 0/15 |
| Empty trace | 9/9 | 11/15 | 4/15 |

Every MuSiQue condition returned the same nine labels. On TwoHopFact, equal accuracy at higher random deletion doses and after empty replay masked item-level changes. Keeping the first half had an accuracy difference of −13.3 percentage points versus full (95% paired bootstrap interval −40.0 to +13.3 points). The larger archived TwoHopFact controls gave 96/115 full versus 83/115 immediate among paired Qwen captures with parsed answers. That is a different comparison and includes more items.

The runner selected masked IDs with the pinned Qwen3-32B tokenizer and sent decoded text to the provider as assistant prefill. Local re-tokenization confirmed the number of retained tokens and sometimes changed token identities. This route gives no server-side verification of token positions. The tokenizer revision is `9216db5781bf21249d130ec9da846c4624c16137` and its SHA-256 is `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`. Model calls used seed 0, temperature 0, reasoning disabled, and a 16-token readout cap.

## Comparison with the puzzle runs

Exact Qwen3-1.7B replay of the 30 held-out synthetic puzzles showed 0/30 changed labels at 30% deletion. Even with independent representative items, 0/30 changes would still permit a change rate of about 9.5% at a one-sided 95% bound. These were six frozen items per hop level, from one to five. [Exact replay analysis](../README.md)

On the word-level text route, Qwen3-32B's five-hop synthetic results were 30/30 at 30%, 50%, and 70% random deletion, 21/30 at 90%, and 8/30 with an empty trace. Removing the last 70% scored 13/30. The explicit gold entity survived 70% random deletion in 27/30 items and appeared in 0/30 inputs after the last 70% was cut. That is a literal text check, including possible restated facts. It does not identify a causal mechanism. [Archived synthetic scores](../../injection/text_route/shared_or/README.md)

The counts and paired intervals can be regenerated from the public team artifacts. This command makes no model calls.

```sh
python -m src.ablate.robustness --scored results/ablation/cross-task-robustness/responses.jsonl --out results/ablation/cross-task-robustness/metrics.csv --figure results/ablation/cross-task-robustness/figure.png
```

To rerun model scoring, use the pinned local tokenizer asset, the archived input shards, and a locally configured OpenRouter credential. The two batches reuse their sampled items and the second resumes the first output.

```sh
python -m src.ablate.benchmark_replay --tokenizer-json /path/to/tokenizer.json --out .runs/robustness-rerun/responses.jsonl --max-requests 96
python -m src.ablate.benchmark_replay --tokenizer-json /path/to/tokenizer.json --out .runs/robustness-rerun/responses.jsonl --datasets closedbook_16k --per-hop 15 --max-requests 96 --resume
```
