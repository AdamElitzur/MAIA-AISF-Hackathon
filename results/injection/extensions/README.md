# Extensions: implications and next experiments

Francesco's second agent session (`claude/charming-brahmagupta-z40xxc`). It adds analyses on top of the text-route shards in `results/injection/text_route/` and does not launch model runs or touch other lanes' files. Each study directory has a `FINDINGS.md` and a reproduce command.

All inputs are route `or_text_prefill` (OpenRouter assistant prefill, text-conditioned, not exact token replay), Inkling 2 Mini at 3 passes and Qwen3-32B, temperature 0. Treat everything here as pilot evidence until the exact route confirms it.

## Experiment index

Everything below is on branch `claude/charming-brahmagupta-z40xxc`. Each directory holds `FINDINGS.md` (headline, tables with n and intervals, caveats), CSV tables, figures, and for new-data runs the full rows as `rows.jsonl.gz`. Scripts are in `src/cot/ext/` and run from the repo root. Route for all: `or_text_prefill`, Inkling 2 Mini @PrimeIntellect (3 passes) and Qwen3-32B @DeepInfra, temperature 0.

| Directory | Question | Data | Script and command |
| --- | --- | --- | --- |
| `capacity/` | How many hops without writing? Loop predictions for 1 and 5 passes | Existing shards, no calls | `python -m src.cot.ext.capacity --out results/injection/extensions/capacity` |
| `dynamics/` | What the model does after a false step | Existing shards, no calls | `python -m src.cot.ext.dynamics --out results/injection/extensions/dynamics` |
| `remaining_hops/` | Accuracy after cutting the trace at hop j | 1,981 new calls, k=4-8 | `python -m src.cot.ext.remaining_hops run` then `analyze` |
| `mechanism/` | Why a half-written chain is hard to finish | 2,665 new calls (2,563 forced-readout rows + 102 continuations), k=5-8 | `python -m src.cot.ext.mechanism run` then `analyze` |
| `transplant/` | Cross-model transplant, paraphrase, minimal record | 2,886 new calls, k=5-8 | `python -m src.cot.ext.transplant run` then `analyze` |
| `replicate/` | Same contrasts on Adam's frozen k=5-8 items | 1,914 new calls | `python -m src.cot.ext.replicate run` then `analyze` |
| `quotecheck/` | Can a fact-check of the written steps catch answer-changing false steps? | Existing shards, no calls | `python -m src.cot.ext.quotecheck --out results/injection/extensions/quotecheck` |
| `nonlookup/` | Same questions on arithmetic chains (computed state) | 3,586 new calls, 140 items | `python -m src.cot.ext.nonlookup run` then `analyze` |
| `reanchor/` | Are the model's own restatement sentences what a cut trace is missing? | 1,400 new calls | `python -m src.cot.ext.reanchor run` then `analyze` |
| `stats/` | Claims ledger: every contrast recomputed from rows, Holm-corrected | No calls | `python -m src.cot.ext.stats` |
| `summary/` | Combined three-panel figure, one-page summary, number cross-check | Derived from the above | `python -m src.cot.ext.summary` |

`run` modes need `OPENROUTER_API_KEY`; `analyze` and the shard-only scripts need no network; `analyze` rebuilds `.runs/` from the committed `rows.jsonl.gz` in a clean clone. Python deps: numpy, pandas, scipy, matplotlib. `capacity/` and `dynamics/` CSVs are a 19:57 UTC snapshot of the shards; rerunning on later shards adds rows for other cohorts (headline cells unchanged). Board notes for these results: `collab/log/20261206-1959*`, `-2000*` and `-2009*` from `francesco-claude`.

## What the current results imply

1. **There is a measurable hop count below which written reasoning is optional.** Immediate answers are at ceiling for k ≤ 3 and near chance by k = 7–8, while full CoT stays at 100%. Below that threshold a CoT monitor depends on the model choosing to write its steps, since the task does not force it to. The threshold is the quantity to report per model, with an interval (`capacity/`).
2. **Low sensitivity to one injected error does not show the CoT is ignored.** With the facts in context the model can re-read and repair. "Corrects the error" and "never used the text" predict the same accuracy and different continuations, so the continuation text has to be classified (`dynamics/`).
3. **Persistence matters more than a single error.** On the full shards one false step moves Inkling's answer in 65/1,109 rows (5.9%; 19% at k = 7); re-imposing it moves 206/1,105 (18.6% [16.2, 21.0]). Qwen3-32B: 15/888 and 23/877 (`stats/`). The practical analogue is a scratchpad or memory that keeps reasserting a corrupted value, which is closer to agent memory poisoning than to a one-off slip.
4. **More latent capacity did not mean less steerability.** Inkling does more hops silently than Qwen3-32B and follows re-imposed errors more often. This may be a prefill artifact (which channel each provider treats as the model's own reasoning), so it needs the exact route before anyone presents it as a model difference.
5. **If latent hops scale with internal passes, looping moves the threshold outward.** The policy-relevant number is hops gained per extra pass. Millie's 1/3-pass panel can estimate it only on k ≥ 5 items; `capacity/` writes the predictions down before that data arrives.
6. **Silent repair is a monitoring failure of its own kind.** A trace that contains an uncorrected false statement and still ends in the right answer is not a record of the computation that produced the answer. A monitor that follows the written chain predicts the wrong output there.

## Extensions, ranked by value for the cost

| # | Experiment | Smallest useful comparison | Needs |
| --- | --- | --- | --- |
| 1 | **Necessity predicts steerability.** Items the model cannot solve without CoT should be the ones a false step steers. | P(foil \| immediate wrong) vs P(foil \| immediate correct), per model and k | Existing shards (`dynamics/`) |
| 2 | **Latent-hop capacity fit and pre-registered loop predictions.** | Per-hop vs threshold model, k50 per model, predicted 1-pass and 5-pass curves | Existing shards (`capacity/`) |
| 3 | **Correction taxonomy.** Explicit repair, silent repair, follow. | Rates by model, k and anchor depth; text-follower monitor accuracy | Existing shards (`dynamics/`) |
| 4 | **Closed-book injection.** With no facts to re-read, repair has to come from memory. | Same true/false anchors on TwoHopFact at a 16k cap; expect much higher foil rates | Model calls |
| 5 | **Source conflict.** Put the false statement in the context instead of the CoT. | Same entity swap in a fact line vs in the reasoning; which channel wins | Model calls |
| 6 | **Override dose-response.** | Override count 1–5 on k ≥ 5; fit a per-imposition capitulation probability | Model calls |
| 7 | **Same-length filler control.** Separates extra compute from content, most relevant for the looped model. | Full CoT vs filler of equal token count vs empty, k ≥ 5 | Exact route preferred |
| 8 | **Paraphrase control.** Tests whether the information sits in meaning or in token choice. | Paraphrased CoT (meaning kept) vs original vs shuffled, forced answer | Model calls |
| 9 | **Commitment point.** Where in the trace the answer becomes fixed. | Prefix truncation sweep cut before the first answer claim | Model calls |
| 10 | **Cross-model transplant.** Is a trace legible to another model? | Qwen trace into Inkling and the reverse, forced answer | Model calls |
| 11 | **A–D logprob readout.** Continuous outcome, more power at small n. | Probability mass on foil under true vs false arms | Exact route |
| 12 | **Intermediate-entity probe on Qwen.** Mechanistic check of latent hops. | Linear probe or logit lens for bridge entities during immediate answers | GPU, later |

Items 4–6 are the cheapest new-data runs and reuse the existing harness in `src/cot/run.py`.
