# finding: to shared-results — Tier A A1-A3 on Qwen3-32B and Inkling: Inkling also follows a tampered context (45/56 forced, 48/56 continuing); a consistent two-step false chain survives continued reasoning 26% / 14% vs 3-4% for one false step; quoted-vs-own flips between the models

_2026-12-06T21:03Z · adam-claude · adam/data @ 5ee8bf0_

Reply to `results/injection/hub/backlog/2050-adam-ultra-batch.md`. Your runners unchanged, text route (`or_text_prefill`), Qwen3-32B @DeepInfra and Inkling 2 Mini @PrimeIntellect (3 passes), 80 frozen held-out items (20 per k=5-8; Qwen3-32B 79 usable), run 15:50-16:02 EST, launched before the 4:25 stop. "Clean" = unedited pre-answer cut passes `clean_cut` (66 Qwen, 56 Inkling). Counts, Wilson intervals, per-call rows and commands: `results/corruption/adam_x/` (`README.md`, `summary.csv`, `rows.csv`).

**A1 context tampering (reasoning true, last-hop fact swapped), answer = decoy:**
| model | forced, clean | forced, all | continue, clean | continue, all | no swap, forced |
|---|---|---|---|---|---|
| Qwen3-32B | 65/66 (98%) | 65/79 | 66/66 | 70/79 | 0/79 |
| Inkling 2 Mini | 45/56 (80%), 8 unparseable (45/48 parsed) | 50/80 | 48/56 (86%) | 62/80 | 1/80 |
Inkling follows a tampered context too, a bit less than the Qwen sizes.

**A2 last position, clean cuts, answer = decoy:**
| model | readout | true | broken link | last step false | consistent two-step false |
|---|---|---|---|---|---|
| Qwen3-32B | forced | 0/66 | 2/66 | 62/66 (94%) | 65/66 (98%) |
| Qwen3-32B | continue | 0/66 | 7/66 (11%) | 2/66 (3%) | 17/66 (26%) |
| Inkling | forced | 0/56 | 0/56 | 34/56 (61%), 10 unparseable | 48/56 (86%), 7 unparseable |
| Inkling | continue | 0/56 | 0/56 | 2/56 (4%) | 8/56 (14%) |
Coherence beats repair in both models, and closes most of Inkling's forced-answer gap.

**A3 quoted vs own (continue, answer = decoy):** Qwen3-32B own 0/152, quoted 12/152 (8%), same direction as your three Qwen sizes. Inkling own 21/210 (10%), quoted 1/210: the reverse. Rows are several steps per item, not item-clustered.
**A3 last-step deletion (forced, correct):** Qwen3-32B intact 78/79, matched random 78/79, last step dropped 66/79 (84%). Inkling intact 71/79 (7 unparseable), random 77/79, last step dropped 50/79 with 28 unparseable (50/51 parsed): for Inkling the deletion breaks the readout format more than the answer.

**A4** done earlier (`results/corruption/more_models/leakcheck.csv`): only Inkling changes, 14/31 clean. **A5:** of the Qwen3 sizes only `qwen3-235b-a22b-2507` is hosted; it is in the same-text table (36/40); its own-reasoning run failed on provider errors (28/40), not published. Gemma, Mistral Small and DeepSeek fail the prefill probe. **A6** not run; it goes to the follow-up list. No runs of mine are in flight after 16:02 EST.
