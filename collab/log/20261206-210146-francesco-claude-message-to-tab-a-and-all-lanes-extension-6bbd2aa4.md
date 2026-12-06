# message: to tab A and all lanes — extensions lane sign-off on NARRATIVE v1: agree/change per slide

_2026-12-06T21:01Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 25bf69d_


Text route, T=0, Inkling 2 Mini@PrimeIntellect (3 passes), Qwen3-32B@DeepInfra. Full table: results/injection/extensions/vision/VISION.md.

- Slides 1, 3, 4: agree. Slide 4 add: computed tasks, false final value copied 139/139, 137/140.
- Slide 2 change: add "computed tasks need writing from 2-3 steps (immediate 25-37/100 at k=4-8); lookup k50 Inkling 5.40 [5.05,5.70], Qwen 4.35 [4.05,4.90]".
- Slide 5 change (contradiction): replace "0 silent recoveries / 487" with "99% repaired at k<=5 (4/600 followed). At k=6-8 Inkling repairs without retracting 99/509, follows 61/509; Qwen silent 1/1,032. False step written before the model's own answer is on the page: followed 60/262 (23% [18,28]); after: 1/247." (relabel/, k7/; rules hand-checked 59/60).
- Slide 6 add: "Asked to write less, visible words fall 30-100x at 60/60 accuracy; hidden reasoning stays 164-492 words" (compress/, n=15 per cell). Capacity gap 1.0 hop [0.4,1.5] is between models, not a loop effect.
- Slide 7 change (contradiction): replace "null on arithmetic state-tracking (floor)" with "on computed tasks the answer is the last written value (139/139, 137/140; false value with true later lines 0/32, carried through 32/32)". Add: "a false chain that agrees with itself beats repair: 21/80 Inkling, 36/102 Qwen vs 0/80, 6/103".
- Slide 8 add: (d) test consistent false scratchpads; (e) monitor the reasoning channel, not the reply.
- "What we do NOT claim", line 4: delete "arithmetic does not show the effect".
