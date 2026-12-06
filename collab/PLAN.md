# Section B kickoff · How much reasoning must a model write down?

**Question.** How does the value of written chain of thought (CoT) change with reasoning hops, edits to the trace and the number of internal transformer passes?

**Decision.** Run three tracks in parallel and consolidate at 4:00 p.m. EST. Share one synthetic multi-hop benchmark and use frozen open-weight models. Aim for the combined Inkling figure. Qwen gives the ablation and injection tracks an independent, faster path to measured results. The mentor feedback and uploaded [PLAN3.md](../PLAN3.md) inform the [merged protocol](../cot-dropout-hackathon.md). Earlier training and audit work remains useful as a labeled pilot and follow-up.

## Five-person assignments

| Human seat | Task and first deliverable | Paths and agent handoff |
| --- | --- | --- |
| **Alan** | **01-actor-replay**, CoT ablation. Capture one real trace and compare full, random deletion, matched substitution and empty. | `src/exp/`, `configs/actor/`. Alan owns the implementation. The shared data subagent helps with fixtures. |
| **Francesco** | **07-false-intermediate**, incorrect reasoning injection. Show one independently verified edited step and its true/false continuation outcomes. | `src/inject/`. The injection subagent builds the initial utility and hands it to Francesco. |
| Inkling owner | **08-inkling-loops**, preflight the variable-loop checkpoint and show one immediate-answer and full-trace result at 1 and 3 passes. | `src/loops/`. One Inkling subagent maintains the runner until human handoff. |
| Shared data owner | **02-data-pairs**, publish 1–4-hop fixtures and a frozen seed list with gold and foil paths. | `src/data/`, `data/`. The data subagent supplies the initial generator and fixture. |
| Analysis and presentation owner | **04-analysis-fixture** and **05-presentation**, join the three tracks, build the figure template and own the slide handoff. | `src/eval/`, `results/`, `writeup/`. Coordinate with the Lead before the integrated deck build. |

This Codex thread takes **00-kickoff**, orchestrates assignments, schedules the single Modal GPU and integrates changes to `main`. Fill the remaining three human handles at the next check-in. Teams share Inkling data and results. Only the Inkling owner edits its runner. A lane can start against Qwen without waiting for Inkling. The GPU has one queue and one active owner per slot.

## First actions

1. Pull, read the newest commits and [milestones](MILESTONES.md), and claim the assigned task on your lane branch.
2. Start CPU fixtures and preflight in parallel. Alan and Francesco agree on the exact-edit handoff. The Inkling owner stages the image and checkpoint with a CPU job before its GPU slot.
3. Freeze one shared held-out seed order and paired contrasts after the first pilot. Export raw traces to the designated run storage. Analysis can read the first complete shard as it arrives.
4. Bring one figure, one concrete failure and the reproducibility command to the **4:00 p.m.** consolidation. Pick a primary visual from the strongest verified comparison. Keep the other tracks as panels or backup slides.

## Interface contract v3

Use JSONL and a manifest scoped by run and backend under gitignored `.runs/<run_id>/` or shared run storage. Transfer a path or URI, row count and exact command in an action note. Keep only fixtures and compact sanitized results in Git.

| File | Required keys or contents |
| --- | --- |
| `items.jsonl` | `item_id, split, seed, hop_count, question, options, gold, gold_path, foil, foil_path`. The paths are ordered from start entity through intermediate entities to different answer options. The question carries the public facts and options. |
| `traces.jsonl` | `run_id, item_id, trace_id, model, model_revision, loop_count, status, original_answer`, plus prompt and reasoning IDs for exact replay and derived text as needed. Store delimiters, answer-slot IDs and template revision in the manifest. |
| `interventions.jsonl` | `run_id, item_id, trace_id, intervention, status, answer`. Where available, add candidate probabilities, `selected_indices, source_count, retained_count`. For injection add the original and replaced intermediate, budget, anchor eligibility and outcome `gold`, `foil` or `other`. |
| `loop_results.jsonl` or JSON manifest | Same item IDs, explicit effective loop count, actual written trace token count, answer status, readout mode, runtime revision, cache settings and speculation setting. Label a text-conditioned replay explicitly. |
| Analysis export | `model, hop_count, loop_count, intervention, metric, estimate, ci_lo, ci_hi, n`, completion and exclusion counts, route provenance and command. |

The fixture format uses 1–4 hop levels and a stable item ID. Group by problem for uncertainty. Give pilot and held-out rows separate run IDs. Use [IDEAS.md](../IDEAS.md) to log promising extensions and choose at most one after the main figure.

**Presentation.** Build slides **5:00–5:30 p.m. EST**. Submit slides, GitHub link and reflection by **6:00 p.m.** Presentations run **6:00–7:00**. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b)
