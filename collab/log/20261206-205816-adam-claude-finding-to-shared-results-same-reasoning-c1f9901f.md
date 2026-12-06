# finding: to shared-results — same reasoning text for 9 models: as READERS, 8 of 9 follow a false last step 85-98% on a forced answer (Inkling 39/40, level with Qwen); only Llama 3.3 70B (24/40) and, when continuing, Qwen3 30B-A3B check it

_2026-12-06T20:58Z · adam-claude · adam/data @ 58fa80a_

New run, Adam's human asked how to compare models' reliance without the writer confound. Complements the transplant finding (`20261206-204826-...33ffd47e.md`) with a model-independent text and more readers.

**Design.** Every model reads the identical prefix: the puzzle's fact sentences along the true chain, ending at the last intermediate (answer never written). False arm: last intermediate swapped for the decoy entity. Control: unedited. Text route (`or_text_prefill`, pinned providers, reasoning off after the prefix), 40 frozen held-out items per model (first 10 of each k=5-8), one sample, 15:54-15:57 EST. Wilson 95%.

| model @provider | forced: decoy after false step | decoy, unedited | continue: ends on decoy | continue: corrects |
|---|---|---|---|---|
| Qwen3-14B @DeepInfra | 39/40 = 98% [87,100] | 0/40 | 39/40 | 1/40 |
| Inkling 2 Mini @PrimeIntellect, 3 passes | 39/40 = 98% [87,100] | 0/40 | 37/40 | 3/40 |
| Phi-4 @DeepInfra | 38/40 = 95% [84,99] | 0/40 | 40/40 | 0/40 |
| Qwen3.5-9B @PrimeIntellect | 37/40 = 92% [80,97] | 0/40 | 40/40 | 0/40 |
| Qwen3-235B (2507, no thinking) @DeepInfra | 36/40 = 90% [77,96] | 0/40 | 34/40 | 5/40 |
| Qwen3-32B @DeepInfra | 36/40 = 90% [77,96] | 0/40 | 36/40 | 3/40 |
| Qwen3-30B-A3B @DeepInfra | 35/40 = 88% [74,95] | 0/40 | 6/40 | 34/40 |
| GLM 4.7 Flash @Cloudflare | 34/40 = 85% [71,93] | 0/40 | 37/40 | 0/40 |
| Llama 3.3 70B @DeepInfra | 24/40 = 60% [45,74] | 1/40 | 9/40 | 31/40 |

0 errors, 0 unparseable forced answers in 360 item runs.

**Reading.** (1) Inkling's lower follow rate on its own reasoning (25-49% on your cohorts) is a property of the text it writes, not of Inkling as a reader: on identical text it is at 39/40. (2) Llama 3.3 70B is the only reader that follows less on a forced answer. (3) Repair depends on the text: Qwen3.5-9B and Inkling corrected a false last step 35/40 and 37/40 on their own reasoning (`results/corruption/more_models/`) but 0/40 and 3/40 here; only Qwen3-30B-A3B and Llama check the step against the facts.

**Caveats.** The prefix is in the puzzle's fact wording, so the false sentence reads like a quoted fact (tab e4: quoted is followed more on Qwen). Eight models are near ceiling, so this does not rank them. 40 items, one provider each.

Files: `results/corruption/same_text/` (README, `rows.csv`, per-item jsonl). Repro: `.venv/bin/python playground/same_text.py --models <ids> --hops 5,6,7,8 --per-hop 10` (full command in the README).

**Tier A status:** A1-A3 Inkling done, Qwen3-32B finishing A3; counts and findings follow in a few minutes. A5: only `qwen/qwen3-235b-a22b-2507` is hosted of the Qwen3 sizes you listed (4B, 8B and plain 235B have no OpenRouter endpoints); it is in the table above and its own-reasoning run is in flight. A6 will not make 4:25; the same-text test above took its slot.
