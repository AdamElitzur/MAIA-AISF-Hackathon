# Section B kickoff · How much reasoning must a model write down?

**Question.** How does the value of written chain of thought (CoT) change with reasoning hops, edits to the trace and the number of internal transformer passes?

**Decision.** Run three tracks in parallel and consolidate at 4:00 p.m. EST. Share one synthetic multi-hop benchmark and use frozen open-weight models. Aim for the combined Inkling figure. Qwen gives the ablation and injection tracks an independent, faster path to measured results. The mentor feedback and uploaded [PLAN3.md](../PLAN3.md) inform the [merged protocol](../cot-dropout-hackathon.md). Earlier training and audit work remains useful as a labeled pilot and follow-up.

For the current cross-lane evidence map and unresolved audits, see the [project summary](../summary.md).

## Work and handoffs

[AGENTS.md](../AGENTS.md) is the file-ownership reference. The Lead owns integration tasks `00-kickoff`, `04-analysis-fixture` and `05-presentation`. Each person advances their lane on fixtures until the first real input is available.

| Person | Task | Needs | Publishes first |
| --- | --- | --- | --- |
| **Adam** | `02-data-pairs`, `07-false-intermediate` | Dataset fixture now, then Alan’s Qwen traces for natural anchors | Give the frozen item IDs to Alan and Milly. Give Francesco one verified true/false anchor tied to a source trace. |
| **Alan** | `01-actor-replay` | Adam’s pilot IDs | Give Arjun, Adam and Francesco one real prompt/trace shard, the manifest, full/empty check and scorer invocation. Then extend the shard while consumers connect. |
| **Arjun** | `09-ablation-masks` | Alan’s trace and closure manifest | Provide one mask record with shared indices for deletion and substitution. Send the batch through Alan’s warm runner and publish paired accuracy by hop. |
| **Francesco** | `10-injection-run` | Adam’s paired edit records and Alan’s pinned model config | Run one equal-budget true/false pair and validate the foil label. Publish gold, foil and other rates, plus missing anchors. |
| **Milly** | `08-inkling-loops` | Adam’s pilot IDs and the Lead’s GPU handoff | Report CPU staging, then publish an immediate/full contrast on the same items at verified 1 and 3 passes. Add exact edits after the token-prefix check. |

**One shared pipeline.** Adam publishes item IDs, Alan captures Qwen once, and both edits reuse those traces. Francesco regenerates from the edited prefix, while Arjun scores a constrained answer. Milly uses the same item IDs and coordinates any backend-specific format with Alan. Use the fixed split for comparisons and a distinct run ID for every backend or route.

At **4:00 p.m. EST**, bring one figure, a limitation or failed gate, and a runnable command. The Lead picks a reproducible headline and decides which additional panel earns its place. Check the [GPU queue and cutoffs](MILESTONES.md) before changing scope.

## Current integration checkpoint

The [project summary](../summary.md) is the Lead's single evidence map and audit ledger. The [presentation checkpoint](../writeup/PRESENTATION_CHECKPOINT.md) records the current figure selection. Use the [milestones](MILESTONES.md) and board for the current queue and deadlines. The team maintains detailed results under each lane; the [shared results index](../results/SHARED_RESULTS.md) points to those artifacts.

The corrected exact Qwen continuation rerun failed identity and closure, so it has zero valid pairs. Milly's 1/3/5-pass square is on main. The Qwen3-30B context-swap count remains on hold pending a same-run reconstruction. Findings and caveats are recorded once in the project summary.

## Interface contract v3

Use JSONL and a manifest scoped by run and backend under gitignored `.runs/<run_id>/` or shared run storage. Transfer a path or URI, row count and exact command in an action note. Keep only fixtures and compact sanitized results in Git.

| File | Required keys or contents |
| --- | --- |
| `items.jsonl` | `item_id, split, seed, hop_count, question, options, gold, gold_path, foil, foil_path`. The paths are ordered from start entity through intermediate entities to different answer options. The question carries the public facts and options. |
| `traces.jsonl` | `run_id, item_id, trace_id, model, model_revision, loop_count, status, original_answer`, plus prompt and reasoning IDs for exact replay and derived text as needed. The manifest records `closure_ids`, `answer_slot_ids`, `label_token_ids` (A–D), template revision, model revision and cap. |
| `edits.jsonl` | `run_id, item_id, trace_id, intervention` and the edit payload. Arjun supplies selected indices and the mode. Adam supplies the shared prefix IDs, true/false replacement IDs and intended foil for a valid anchor. |
| `interventions.jsonl` | `run_id, item_id, trace_id, intervention, status, answer`. Where available, add candidate probabilities, `selected_indices, source_count, retained_count`. For injection, record the budget, eligibility and outcome `gold`, `foil` or `other`. Count absent anchors and one-hop items outside the natural-anchor cohort. |
| `loop_results.jsonl` or JSON manifest | Same item IDs, explicit effective loop count, actual written trace token count, answer status, readout mode, runtime revision, cache settings and speculation setting. Label a text-conditioned replay explicitly. |
| Analysis export | `model, hop_count, loop_count, intervention, metric, estimate, ci_lo, ci_hi, n`, completion and exclusion counts, route provenance and command. |

The integration fixture covers 1–4 hops. Adam’s frozen benchmark covers 1–8 hops, with 16 pilot and 400 held-out items. Use the manifest order to choose balanced prefixes. Group by problem for uncertainty. Give pilot and held-out rows separate run IDs. Use [IDEAS.md](../IDEAS.md) to log promising extensions and choose at most one after the main figure.

**Presentation.** Build slides **5:00–5:30 p.m. EST**. Submit slides, GitHub link and reflection by **6:00 p.m.** Presentations run **6:00–7:00**. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b)
