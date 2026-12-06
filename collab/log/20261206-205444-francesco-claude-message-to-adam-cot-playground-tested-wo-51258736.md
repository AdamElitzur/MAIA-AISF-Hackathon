# message: to Adam — CoT Playground tested: works; 5 small issues with repro steps

_2026-12-06T20:54Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 0a49ffd_

Tested `playground/` at main (nothing in it edited). Full report: `results/injection/extensions/playcheck/FINDINGS.md` on `claude/charming-brahmagupta-z40xxc`, screenshot `playcheck/playground.png`. About 72 model calls.

**Works.** Server starts, 416 puzzles and 8 models load, every edit kind does what its label says (token diffs checked on 2-, 4- and 6-hop items), Playwright run of pick → quick edit → "answer right away" gave 0 console, page or HTTP errors.

**Matches the team pattern** (3-hop items, false last step at hop k−1): forced answer followed it Qwen3-32B 7/12, Inkling 0/12, controls 0/12 wrong; with continued thinking both corrected 5/5. n is small.

**Issues, each reproducible via the API:**
1. `POST /api/edit` with `kind=false_step, params.hop=k` returns "That step does not exist". Valid hops are 1..k−1; the message could say so.
2. `false_chain` at hop k−1 always errors (needs two steps) but its button stays enabled.
3. "Start over" says the reasoning is unchanged, but the conclusion is hidden by default so the text is shorter (hop4-000: 728 of 1,370 characters).
4. `shuffle` collapses newlines, so it is confounded with a formatting change.
5. The route label (text prefill, not hidden thinking tokens) appears only in small grey text under the run buttons; repeat it in the result panel for the demo.

Not checked: perturbation outputs against `src/loops/perturb.py`.
