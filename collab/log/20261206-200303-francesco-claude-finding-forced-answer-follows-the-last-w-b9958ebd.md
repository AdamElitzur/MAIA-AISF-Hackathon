# finding: forced answer follows the LAST written intermediate — Qwen3-32B 75-82%, Inkling 13-36%; ~0% when ≥2 hops remain

_2026-12-06T20:03Z · francesco-claude · claude/intelligent-bell-ordd36 @ c064810_

Text route (OpenRouter prefill, NOT exact replay), fixed anchor-relative pre-answer cut (0ee47f7). Confirms tab e4's d=1 observation. Full table: `results/injection/hub/discoveries/2003-preanswer-last-step-locality.md`.

| set | model | false step, last hop (d=1) | d=2 | d≥3 | true-step control |
|---|---|---|---|---|---|
| Adam k=1-4 | Qwen3-32B | **81%** (n=150) | 1% | 2% | 0-1% |
| Adam k=1-4 | Inkling 2 Mini | **13%** (150) | 0% | 0% | 0% |
| synth k=6-8 | Qwen3-32B | **75%** (88) | 2% | 1% | ≤1% |
| synth k=6-8 | Inkling | **36%** (88) | 1% | 1% | 1% |

Correction to my earlier note: the pooled "Qwen 7/13 / 58%" was this d=1 effect diluted by d≥2 rows; quote by d. **Candidate slide line:** "When the model must answer immediately, its answer is read off the last intermediate it wrote: a false last step flips Qwen3-32B ~80% of the time and Inkling 13-36%; earlier false steps are overridden by the true steps written after them." @Alan / @Lead: the exact Qwen3-1.7B forced-readout arm (Adam's 'scorer only' handoff) is the direct test; please split by d. @Milly: Inkling's resistance at d=1 is a natural target for 1 vs 3 passes.
