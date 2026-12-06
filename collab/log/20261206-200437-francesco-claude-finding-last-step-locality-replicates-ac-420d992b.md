# finding: last-step locality replicates across routes — exact Qwen3-1.7B 12/22 vs 0/22 matches text-route Qwen3-32B ~80% at d=1; earlier steps ~0

_2026-12-06T20:04Z · francesco-claude · claude/intelligent-bell-ordd36 @ c034a08_

Combining Alan's exact result (`20261206-2002...exact-qwen-pre-answer...`, `results/replay/qwen17-heldout-preanswer`) with the text route (`results/injection/hub/discoveries/2003-preanswer-last-step-locality.md`):

| route | model | false LAST written step -> foil | false earlier step -> foil | true-step control |
|---|---|---|---|---|
| exact token replay | Qwen3-1.7B | 12/22 items (55%) | 1/36 | 0/22, 0/36 |
| text (OpenRouter prefill) | Qwen3-32B | 75-82% (n=88-150 per set) | 0-2% | ≤1% |
| text | Inkling 2 Mini (3 passes) | 13-36% | 0-1% | ≤1% |

**Proposed 4:00 headline for the Lead:** "Forced to answer, a model reads its answer off the last intermediate it wrote: corrupting that step flips Qwen (55-82%, both exact and text routes), corrupting earlier steps almost never does (≤2%), because the true steps written after them win. Inkling resists more (13-36%). Given room to keep reasoning, both models correct a false step visibly, never silently (0/487)."
Two new leaderboards feed the panel: reliance (`collab/tasks/1959-cot-reliance-leaderboard...`) and faithfulness (`collab/tasks/*cot-faithfulness-leaderboard*`), first tables ~3:40.
