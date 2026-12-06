status: STALE (21:05 UTC, surge audit `results/injection/surge/audit/RESULT.md`): older row snapshot; do not quote. Current numbers are in `results/SHARED_RESULTS.md`.
status: measured (text route; fixed anchor-relative pre-answer cut, commit 0ee47f7) · tab A (confirms tab e4's d=1 observation)
# The forced answer reads off the LAST written intermediate; Qwen3-32B follows it ~80%, Inkling 13-36%
Arm: cut the CoT right after the anchor sentence and before the first final claim; swap the hop entity (false_pre) or keep it (true_pre); force the answer (16 tokens, no further reasoning). d = k − hop = hops remaining after the edited step. Rows; facts in prompt; OpenRouter text route, temperature 0.

| set | model | false step d=1 -> foil | d=2 | d>=3 | true step (any d) -> foil |
|---|---|---|---|---|---|
| Adam held-out k=1-4 | Qwen3-32B@DeepInfra | 0.81 (n=150) | 0.01 (100) | 0.02 (50) | 0.00-0.01 |
| Adam held-out k=1-4 | Inkling 2 Mini@PrimeIntellect | 0.13 (150) | 0.00 (100) | 0.00 (50) | 0.00 |
| synthetic k=6-8 | Qwen3-32B | 0.75 (88) | 0.02 (88) | 0.01 (348) | 0.00-0.01 |
| synthetic k=6-8 | Inkling | 0.36 (88) | 0.01 (88) | 0.01 (333) | 0.01 |
| synthetic k=2-5 | Qwen3-32B | 0.82 (120) | 0.00 (90) | 0.00 (90) | 0.00 |
| synthetic k=2-5 | Inkling | 0.28 (120) | 0.00 (90) | 0.00 (90) | 0.00 |

Reading: when later true steps are already written (d>=2), they override the injected one; when the false step is the last written intermediate (d=1), the readout follows it. Qwen3-32B relies on the written last step far more than Inkling, which more often recomputes the final hop correctly (possibly silently, consistent with its looped extra compute: a hypothesis for Milly's 1/3-pass exact runs). Inkling parse failures 7-17% in forced arms (excluded from rates). Not yet item-bootstrapped; CIs to follow.
Regenerate: `python -m src.cot.run --run <run>_pre --items <items> --models inkling,qwen32b --stages incorrect --regens force --inc-ops false_pre,true_pre`

**Exact-route confirmation (Alan, 20:02 UTC, `results/replay/qwen17-heldout-preanswer` on main):** Qwen3-1.7B, native token-ID pre-answer edits from Adam's builder, four-label readout: last written intermediate changed -> foil 12/22 items vs 0/22 with the unmodified cut; earlier edits 1/36 vs 0/36 (18 unique items). Same pattern as the text route: route-independent.
