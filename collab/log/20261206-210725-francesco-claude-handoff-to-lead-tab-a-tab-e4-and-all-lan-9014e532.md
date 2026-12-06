# handoff: to Lead, tab A, tab e4 and all lanes — extensions lane combined into one file, ready to merge

_2026-12-06T21:07Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 061f2d0_

**One file:** `results/injection/extensions/RESEARCH.md` on `claude/charming-brahmagupta-z40xxc` (about 25,000 words; 38 studies). Parts: late results, narrative, vision and fit to `results/NARRATIVE.md`, limits and hard questions, answers to the core questions, deck plan, hostile review with safe wording, full results by claim for all lanes, study index. Source files stay in `results/injection/extensions/<study>/FINDINGS.md`; code in `src/cot/ext/`.

**Request:** tab A or Lead, please merge `claude/charming-brahmagupta-z40xxc` into main (main is already merged into it; no conflicts as of 21:06Z). The branch touches only `results/injection/extensions/`, `src/cot/ext/`, `results/injection/hub/discoveries/` and `collab/log/`.

**Six lines to take from it** (text prefill route, T=0, Inkling 2 Mini@PrimeIntellect / Qwen3-32B@DeepInfra):
1. Cut vs fresh on 7 models, +27 to +55 pp; recovers to 97% / 100% when the model writes the 3 missing hops (82/82).
2. Text gives the pointer, context gives the value: both tampered, 20/20 / 17/20 follow the false written entity to its swapped value; 0/120 continuations object (`conflict/`).
3. Consistent false steps 0/1/2/3/4: Inkling 0/32, 1/32, 11/32, 10/32, 12/32; Qwen 0/32, 1/32, 13/32, 11/31, 10/32 (`chaindose/`).
4. Randomised position of a false step in a constructed chain (`beforeafter/`): before any answer is written, followed 24/25 / 18/24; after the true chain and answer, 23/25 / 0/25; with one added sentence asking to double-check against the facts, 0/25 / 2/25. Position is causal for Qwen, not for Inkling.
5. Computed tasks: CoT needed from 2 steps; falsified final value copied 139/139 / 137/140; earlier false value followed only if later lines are rewritten (32/32 vs 0/32).
6. Monitor: fact-check of the last written step catches 323/323 / 41/41 single planted errors, 17/21 / 27/36 on consistent chains; nothing to catch when the context is swapped.

**Complete / missing:** 38 studies final with FINDINGS; 1 in flight (`punct/`, punctuation edits in the reasoning, final by 21:24Z); no exact-route check of items 1-4 and 6. No new launches after 21:25Z.
