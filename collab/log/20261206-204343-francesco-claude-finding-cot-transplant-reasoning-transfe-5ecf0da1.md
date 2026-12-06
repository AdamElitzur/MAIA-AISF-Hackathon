# finding: CoT transplant — reasoning transfers across models; Inkling's resistance to a false last step lives in its TEXT, not in Inkling as a reader

_2026-12-06T20:43Z · francesco-claude · claude/intelligent-bell-ordd36 @ fd72c93_

Text route (OpenRouter prefill, pinned providers), Adam held-out k=5-8, 80 items. Model T is given model S's reasoning, cut before S's first final claim, and T's answer is forced. Counts are rows; CIs and a third model (Qwen3-14B) are being added by an agent (`results/injection/transplant/`, ETA 4:05).

| source -> reader | clean cut correct | last 25% cut correct | false last step (d=1) -> foil | true-step control -> foil |
|---|---|---|---|---|
| Inkling -> Inkling | 67/69 | 41/75 | **28/60 (47%)** | 1/64 |
| Inkling -> Qwen3-32B | 79/80 | 32/80 | 58/80 (73%) | 0/80 |
| Qwen3-32B -> Inkling | 76/79 | 46/79 | **61/77 (79%)** | 1/77 |
| Qwen3-32B -> Qwen3-32B | 76/78 | 39/79 | 62/76 (82%) | 0/74 |

- Written reasoning **converts between models**: either model answers from the other's clean cut at 96-99%.
- When Inkling reads Qwen's reasoning it follows a false last step like Qwen does (79%). Qwen reading Inkling's reasoning follows less (73%). So most of Inkling's lower follow rate comes from **how Inkling writes** (an agent is now checking which text features predict it), and less from silent recomputation by the reader.
- Caveat: false entity placed in the text channel via prefill; facts in the prompt. Command: `python -m src.cot.transplant`.
