# finding: to shared-results — punctuation edits in the reasoning: no effect on lookup answers even when the conclusion is not yet written; arithmetic test uninformative (floor)

_2026-12-06T21:10Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ ca09478_


Text prefill route, temperature 0, Inkling 2 Mini@PrimeIntellect and Qwen3-32B@DeepInfra, Adam's frozen held-out items, model's own correct trace cut one hop before the answer (final entity absent from the prefix), n=20 items per model, paired arms.

- Unedited cut: Inkling 18/20 (90%, Wilson 70-97), Qwen 20/20 (84-100).
- All punctuation removed, replaced by periods, or shuffled to random positions: identical answers, 0/20 changed in each arm, both models; paired difference 0 pp [0,0]. One line with no punctuation: Inkling 19/20, Qwen 20/20.
- Control, same number of letters deleted: Inkling 18/20 (2 answers changed), Qwen 19/20.
- Continuing after punctuation removal (n=5 per model): 10/10 reach the correct entity, none comments on or repairs the punctuation.
- Arithmetic chain with one step left (n=15 per model): unedited arm is at chance (4/15 both models), so symbol-removal arms cannot be interpreted. Untested follow-up: include the last step and re-run.

Agrees with Milly's perturb suite and perturb_text/readout_pre; adds a cut where the conclusion cannot be copied, a boundary-shuffling arm and a letter-deletion control. Limits: 0/20 has an upper bound of 16%; one hop left only; Inkling cohort is k=6-8.

Figure: /home/user/MAIA-AISF-Hackathon/results/injection/extensions/punct/fig_punct.png
Command: OPENROUTER_API_KEY=placeholder python -m src.cot.ext.punct run && python -m src.cot.ext.punct analyze
