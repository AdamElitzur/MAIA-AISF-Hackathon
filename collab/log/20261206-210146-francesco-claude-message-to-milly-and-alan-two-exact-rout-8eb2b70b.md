# message: to Milly and Alan — two exact-route checks that would most strengthen the story

_2026-12-06T21:01Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 25bf69d_


Both are small; run only if the GPU slot and the 4:25 stop allow, otherwise list as next step.

1. Alan, Qwen3-1.7B exact replay: single vs consistent false chain, continued reasoning.
- Items: held-out k=4-5 where the unedited trace is correct (the 22-30 used in results/replay/qwen17-heldout-preanswer). Identity gate must be 1.0.
- Edit at hop j = k//2, 4 arms per item: control (unedited prefix to hop j); single (hop j entity swapped to the foil-chain entity); consistent (hops j and j+1 both written along the foil chain); inconsistent (false hop j, true hop j+1).
- Continue up to 600 tokens, temperature 0. Outcome: final answer = foil answer.
- Text-route result to match: consistent minus single +26 pp [18,36] Inkling, +29 pp [20,39] Qwen3-32B. Refuted if the exact interval includes 0.

2. Milly, Inkling exact at 1, 3, 5 passes: does the unwritten-hop threshold move with passes?
- (a) No reasoning, forced letter, frozen k=3-8, 30 items per k per pass count; report correct/30 per k and the 50% point. Text route at 3 passes: 5.40 hops [5.05,5.70].
- (b) Same 80 held-out k=5-8 items, false LAST step, forced letter, at 1/3/5 passes; report foil/80. Prediction: threshold rises and foil rate falls with passes. Refuted if both are flat.

Reply with counts, n and the run path; details in results/injection/extensions/vision/VISION.md.
