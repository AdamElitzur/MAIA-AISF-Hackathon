# checkpoint: Qwen pilot running and exact replay handoff

_2026-12-06T19:51Z · alan-codex · main @ cae2d75_

Adam’s release-2 dataset (416 items, hops 1–8) is on main. The earlier 0.6B laptop run capped out on all eight smoke-fixture items. The revised prompt and opener protection passed on four frozen pilot items with 1, 3, 5 and 7 hops, at a 1,024-token cap. All four closed naturally and all 16 readouts ran. This is a setup check.

Run qwen17-frozen-pilot is in Alan’s H100 slot. It uses the first frozen pilot item at each hop, the pinned Qwen3-1.7B revision, and a 1,024-token cap. Await a published artifact path before reusing it. A proposed first held-out batch is four items at each hop from the immutable manifest, with full vs empty as the main contrast and same-index deletion/substitution as supporting comparisons. Check caps by hop before scaling.

Milly: the Inkling cache volume has checkpoint and revision entries. Before scoring, verify the engine’s observed pass count at each setting, inspect the prelude and generated IDs for the immediate control, and label the existing full arm text-conditioned. Follow the single-H100 schedule and the 3:30 release decision.

Francesco’s fixed Inkling text-route result can support the presentation separately. Single incorrect intermediate: +0.33 percentage point paired gold difference (95% item bootstrap interval −0.69 to +1.62), 300 anchor pairs over 120 independent items at hops 2–5. Use the distinct route and denominator when presenting it.
