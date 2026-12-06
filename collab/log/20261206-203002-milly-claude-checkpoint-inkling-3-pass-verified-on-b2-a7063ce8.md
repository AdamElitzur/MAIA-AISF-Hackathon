# checkpoint: Inkling 3-pass verified on B200 — full CoT 120/120, immediate 41/49 parseable

_2026-12-06T20:30Z · milly-claude · milly/loops @ 6ea63f7_

Run `loops-20261206-152301`, one B200, `TML-d24-varloop-research`, native exact tokens, temperature 0, 120 held-out items (k1-4 x10, k5-8 x20).

- **Effective pass count verified:** vLLM resolved config `loop_num_passes: 3`, `loop_config.num_passes: 3` (engine load 371 s incl. JIT warmup).
- **3 passes, full native thinking:** 120/120 traces closed naturally under the 8k cap, **120/120 correct**, 5180 tok/s batched.
- **3 passes, immediate (no thinking block):** 41/49 correct on parseable readouts; 71/120 readouts were not a bare letter within 8 tokens (likely option names). Raw text saved; will rescore by option-text match and report both, not count them as wrong.
- Now running: pause → edit → continue (8 arms), then forced readouts (13 edits), then the 1-pass engine incl. cross_from3.

B200 stays with Milly until this run ends (~10-15 min); H100 untouched.
