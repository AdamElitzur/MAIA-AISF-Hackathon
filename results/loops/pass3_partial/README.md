# Inkling varloop, 3 passes (partial: 3-pass engine of run loops-20261206-152301)

B200, `thinkingmachines/TML-d24-varloop-research`, native exact tokens, temperature 0, 120 held-out items
(k1-4 x10, k5-8 x20). Effective pass count verified from vLLM's resolved config (`loop_num_passes: 3`).

| arm | result |
|---|---|
| full native thinking | 120/120 traces closed (8k cap), **120/120 correct** |
| pause at 50% -> edit -> continue (8 arms) | **959/960 correct**: Inkling re-derives from the in-context facts |
| whole-trace forced readouts | ~100% for every edit except `entities_only` (0.82 k5-6, 0.63 k7-8) |
| native `immediate` | 41/49 parseable; 71/120 not a letter (model reasons in the visible reply) |

**Confounds, do not read the readout rows as reliance:** 108/120 traces end with "Option B"/"final: B", so
whole-trace edits leave the answer readable. Fixed by `src/loops/runner_forced.py` (pre-answer cut + forced
single letter). `immediate` is superseded by `forced_immediate` from the same script.
Reproduce: `python src/loops/analyze.py <run json> --out <dir>`.
