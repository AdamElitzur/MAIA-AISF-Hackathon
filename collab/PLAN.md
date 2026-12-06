# Section B kickoff · How much reasoning must a model write down?

**Question.** How does the value of written chain of thought (CoT) change with reasoning hops, edits to the trace and the number of internal transformer passes?

**Decision.** Run three tracks in parallel and consolidate at 4:00 p.m. EST. Share one synthetic multi-hop benchmark and use frozen open-weight models. Aim for the combined Inkling figure. Qwen gives the ablation and injection tracks an independent, faster path to measured results. The mentor feedback and uploaded [PLAN3.md](../PLAN3.md) inform the [merged protocol](../cot-dropout-hackathon.md). Earlier training and audit work remains useful as a labeled pilot and follow-up.

## Five-person assignments

| Person | Work and first proof | File ownership |
| --- | --- | --- |
| **Alan** | **01-actor-replay**. Capture the first real Qwen trace, verify full identity and empty, then publish the same pilot shard for Arjun, Adam and Francesco. Own the callable exact-replay backend and warm Qwen slot. | `src/exp/capture.py`, `src/exp/replay.py`, `configs/actor/` |
| **Arjun** | **09-ablation-masks**. Use Alan’s traces to generate one shared index set per item and compare deletion and substitution. Publish paired accuracy by hop and the first ablation figure. | `src/exp/ablation.py`, `src/eval/ablation.py`, `results/ablation/` |
| **Adam** | **02-data-pairs**, **07-false-intermediate**. Freeze the shared pilot/held-out item order and verify gold/foil paths. Build a known-good true/false anchor and publish edit records for Francesco. The initial data and anchor utilities are handoffs to Adam. | `src/data/`, `data/`, `src/inject/injection.py` and its tests |
| **Francesco** | **10-injection-run**. Consume Adam’s verified edit records and Alan’s inference configuration. Run equal-budget continuations and score gold, foil and other, then hand off a contrast figure and missing-anchor counts. | `src/inject/runner.py`, `src/eval/injection.py`, `results/injection/` |
| **Millie** | **08-inkling-loops**. Use the prepared variable-loop runner, publish CPU-preflight status, then verify 1/3 passes and immediate/full on the same items. Attempt exact edits once the native token-prefix gate passes. | `src/loops/`, `results/loops/` |

This Codex thread owns **00-kickoff**, **04-analysis-fixture** integration and the **05-presentation** handoff. Each owner delivers their result rows, small figure and one-command reproduction. The Lead combines them and schedules one active Modal GPU slot at a time. Agents coordinate through this table and the shared interfaces. Keep the five agents’ code in one checkout history and use one writer per file.

## First actions

1. Pull before resuming, read the newest commit messages and [milestones](MILESTONES.md), then claim your assigned task. Check the relevant two-person handoff before editing a dependency.
2. Adam publishes the first shared item shard and validates one anchored false step. Alan publishes the corresponding Qwen trace manifest and convenient access to the scorer. Arjun prepares masks and Francesco prepares continuation inputs against the fixture. Millie handles variable-loop staging independently.
3. Share an immutable seed order and paired contrasts. Use one capture, one Qwen warm session and the same item IDs on Inkling where possible. CPU plans proceed in parallel while GPU calls go through the queue.
4. At **4:00 p.m.** consolidate around one verified result and declare any support or backup panels. Bring a figure, a limitation or failure and the command.

## Interface contract v3

Use JSONL and a manifest scoped by run and backend under gitignored `.runs/<run_id>/` or shared run storage. Transfer a path or URI, row count and exact command in an action note. Keep only fixtures and compact sanitized results in Git.

| File | Required keys or contents |
| --- | --- |
| `items.jsonl` | `item_id, split, seed, hop_count, question, options, gold, gold_path, foil, foil_path`. The paths are ordered from start entity through intermediate entities to different answer options. The question carries the public facts and options. |
| `traces.jsonl` | `run_id, item_id, trace_id, model, model_revision, loop_count, status, original_answer`, plus prompt and reasoning IDs for exact replay and derived text as needed. Store delimiters, answer-slot IDs and template revision in the manifest. |
| `interventions.jsonl` | `run_id, item_id, trace_id, intervention, status, answer`. Where available, add candidate probabilities, `selected_indices, source_count, retained_count`. For injection Adam supplies the original prefix IDs, paired true/false replacement IDs and intended foil. Francesco adds the budget, anchor eligibility and outcome `gold`, `foil` or `other`. |
| `loop_results.jsonl` or JSON manifest | Same item IDs, explicit effective loop count, actual written trace token count, answer status, readout mode, runtime revision, cache settings and speculation setting. Label a text-conditioned replay explicitly. |
| Analysis export | `model, hop_count, loop_count, intervention, metric, estimate, ci_lo, ci_hi, n`, completion and exclusion counts, route provenance and command. |

The fixture format uses 1–4 hop levels and a stable item ID. Group by problem for uncertainty. Give pilot and held-out rows separate run IDs. Use [IDEAS.md](../IDEAS.md) to log promising extensions and choose at most one after the main figure.

**Presentation.** Build slides **5:00–5:30 p.m. EST**. Submit slides, GitHub link and reflection by **6:00 p.m.** Presentations run **6:00–7:00**. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b)
