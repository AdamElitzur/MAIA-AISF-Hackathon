# Inkling prompt-swap audit

Lead CPU audit, December 6, approximately 4:16 p.m. EST. This checks run `prompt_swap-20261206-160307`, native Inkling `thinkingmachines/TML-d24-varloop-research`, with 3-pass source traces and forced single-letter readout. The experiment changes the prompt while retaining an unmodified source trace, a pre-answer cut, or no trace.

## Reproduced counts

The committed export contains 1,440/1,440 valid rows in 18 cells. Each cell contains the same 80 held-out items, 20 per hop count 5–8. The audit checked item identity, arm and pass counts, all prompt and original-answer labels against the dataset, and every summary count. The runner's option rotation and one-line fact edit were reconstructed from the committed code.

| Condition | Reader passes | Prefinal trace: answer follows swapped prompt | Full trace: answer follows swapped prompt | Full trace: original answer |
| --- | ---: | ---: | ---: | ---: |
| Final fact changed to foil entity | 1 | 58/80 | 0/80 | 80/80 |
| Final fact changed to foil entity | 3 | 73/80 | 0/80 | 80/80 |
| Options rotated | 1 | 27/80 | 1/80 | 79/80 |
| Options rotated | 3 | 58/80 | 2/80 | 78/80 |

At three passes, the paired difference in following the swapped fact between the pre-answer and full-trace arms is +91.25 percentage points (95% item bootstrap [85.0, 97.5], 10,000 resamples, seed 0). At one pass it is +72.5 points [62.5, 82.5]. These are differences between trace conditions on the same modified prompt, not isolated effects of a single removed sentence.

The source traces were retrieved from the authorized Modal volume into ignored local storage. The 80 source traces all closed and mention the original gold option entity and an explicit gold-letter reference under a case-insensitive pattern. Reconstructing the runner's pre-answer cut found no option entity or explicit answer claim in any of the 80 prefixes under the same audit. These are pattern checks, not a semantic guarantee.

## Interpretation and limits

A useful connection to the ablation and injection tracks is that the answer changes when the end of the written trace is removed and the prompt's final fact is changed. Completed traces can carry explicit answer cues. When the original option letter conflicts with a rotated option map, the full-trace readout frequently returns the old letter.

- The native fact intervention changes **one** final fact; the separate hosted Qwen context-swap procedure exchanges two facts. Because the original foil path remains in the prompt, both paths can lead to the foil entity. The no-trace baseline is therefore not an ordinary balanced four-option control.
- “Follows CoT” in the export means equality with the **original gold letter**, including in no-trace and pre-answer cells. It does not establish that the trace states a conclusion in those cells. The full-trace check above supports explicit original-answer cues in that arm only.
- The pre-answer cutter searches option names case-sensitively and explicit answer patterns with a fixed regex. The additional case-insensitive audit found zero leaks, but cannot rule out aliases or implicit answers.
- Raw model-facing trace text is not included in the committed sanitized export. Prompt variants were reconstructed using the current runner and dataset; the export alone cannot prove the exact strings used in the historical job.
- One and three passes use one source trace per item and one forced readout per condition. One pass is outside the post-training setting. Prompt changes can create out-of-distribution inputs.

Reproduce the sanitized checks from the repository root:

```sh
python3 writeup/audit_prompt_swap.py
```

[Export](../results/loops/prompt_swap/rows.jsonl) · [Runner](../src/loops/runner_forced.py) · [Original team finding](../collab/log/20261206-210951-milly-claude-finding-keep-the-cot-change-the-prompt-a-f31908d5.md)
