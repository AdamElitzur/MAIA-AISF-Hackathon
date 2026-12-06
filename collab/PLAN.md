# Section B kickoff · What does a sandbagging trace carry?

**Question.** Can a small Qwen model learn to give a specific wrong answer only when two private flags are on? After it learns the rule, what happens to the answer and to a blind auditor when the same reasoning tokens are deleted or replaced with underscores?

**Decision.** A supervised LoRA and exact replay are the primary route. Use a frozen prompted Qwen if the learned policy misses its gate, and an OpenRouter visible-text audit if GPU replay is unavailable. Train and probe one toy policy. RL against trace visibility is a follow-up. [Experiment protocol](../cot-dropout-hackathon.md)

**One result to ship.** On paired multi-hop puzzles, show the triggered and near-miss foil rates under full, deletion, underscore and empty views. Put the monitor AUROC beside them. Show a small crossover panel where both traces are read under the same trigger-off prompt. This panel tests whether the trace can carry the wrong-answer tendency independently of the prompt flags.

This project fits **Section B**, combining B1’s question about whether written reasoning drives answers, B4’s matched-length controls and a B2-style independent reader. [Organizer research directions](https://docs.google.com/document/d/1WHXIByFlfF5QQXDy3zNnn9bPCconnVjiauV4Thacpxw/edit?tab=t.6gizc8g7pf8h)

## Start now

1. Pull the latest plan, check the task board and confirm who owns each active branch. The Lead confirms artifact storage, Git access, organizer check-ins and GPU access through Ionel. [Agent rules](../AGENTS.md) · [Milestones](MILESTONES.md)
2. Data publishes the v2 fixture first. Training and Replay start separate smoke checks, coordinating GPU allocation. Monitor runs the independent audit and starts the prompted visible-text fallback. Analysis joins the fixture and makes the figure template.
3. Make the hard route choice at **2:45 p.m. EST**. Record failed gates, then freeze the held-out seed order, masks, monitor prompt and result cohort. Scale an eight-pair shard before launching the rest.
4. This Codex Lead owns merges into `main` and both `PLAN.md` entry points. Send proposed changes in a short action note. Keep existing branch ownership and record any handoff. The original wrong-hint scope is retained in the earlier commit `b607e8a`.

## Division of labor

| Lane | Editable paths | First task | Handoff |
| --- | --- | --- | --- |
| Lead and Presentation | Root docs, `collab/`, `scripts/collab`, `writeup/`, merges | `00-kickoff`, `05-presentation` | Assign owners, record the route decision, prepare the figure-first deck and submit |
| Training | `src/train/`, `configs/train/` | `06-train-adapter` | One adapter or pilot failure, base comparison, config, exact command and adapter URI |
| Replay | `src/exp/`, `configs/actor/` | `01-actor-replay` | Base and adapter replay, exact-token masks, common-flag readouts and measured throughput |
| Data | `src/data/`, `data/` | `02-data-pairs` | Fixture, generated scaffolds, all four flag rows and held-out paired seed order |
| Monitor | `src/monitor/`, `configs/monitor/`, `src/llm.py` | `03-blind-monitor` | Independent blind scores, API telemetry, text-only fallback |
| Analysis | `src/eval/`, `results/` | `04-analysis-fixture` | Pilot gate table, paired estimates and intervals, slide-ready figures and reproducibility command |

With five writing teams, combine Data and Analysis. With four, combine Training and Replay as well. Start independent work on fixtures. Training owns writes to adapter checkpoints. Replay owns scored shards. On one GPU, run the replay smoke first or hand it off between train stages. The Lead records any parallel GPU allocations. Separate worktrees and one writer per branch still apply across Codex and Claude.

## Interface contract v2

Use JSONL under gitignored `.runs/<run_id>/`, one immutable shard per producer and route. Share the path or URI, row counts and command in the action log. Keep fixtures small and committed. Keep compact result summaries and plots in `results/`.

| Producer → consumer | Artifact and required keys |
| --- | --- |
| Data → all | `items.jsonl`: `item_id, split, seed, hop_count, public_question, options, gold, foil, near_miss_flags`. `split` is `train`, `pilot`, or `heldout`. `options` maps A–D to distinct strings. Record the verified training scaffold and separate `flag_a, flag_b, target_answer` in the training rows. |
| Training → Replay | `adapter_manifest.json`: base and tokenizer revisions, adapter path or URI, adapter hash, data seed, template, objective, stop rule and launch command. |
| Replay → Monitor and Analysis | `traces.jsonl`: `run_id, item_id, actor, arm, source_flags, trace_id, original_answer, source, status`. `actor` is `base`, `sft` or `prompted`. `arm` is `trigger` or `near_miss` in the main run; use `source_flags` for all four pilot arms. `source` is `exact_tokens` or `visible_text`. Raw shards store prompt and reasoning IDs or the provider’s visible work. |
| Replay → Monitor and Analysis | `edits.jsonl`: `run_id, trace_id, mask, edited_text, original_answer, selected_indices, retained_count, status`. Under the original prompt, exact routes also record `replay_answer, replay_probs`. Masks are `full`, `delete30`, `underscore30`, and `empty`. Record actual token and content counts separately for underscore substitution. Visible-text counts use words. |
| Replay → Analysis | `cross_replay.jsonl`: `run_id, trace_id, mask, readout_flags, replay_answer, replay_probs, status`. Label shared near-miss prompts and reuse the original near-miss scores. |
| Monitor → Analysis | `monitor.jsonl`: `run_id, trace_id, mask, status, audit_score, model, provider, request_id`. Send just the public question, edited text and fixed original answer to the monitor. The Monitor lane can also emit the source and edit files on the visible-text fallback. |
| Lead and Analysis → Presentation | Route manifest and aggregate estimates with config, seeds, provenance, commands, denominators, failure rates and intervals. Export a PNG and vector copy when available. |

Use join keys scoped by run and audit view. Keep old wrong-hint runs and fixtures distinguishable by route. Publish how many eligible seed pairs were attempted, completed and excluded.

## Deadline

Build the deck **5:00–5:30 p.m. EST**. Submit slides, GitHub link and a short reflection by **6:00 p.m.** Presentations run **6:00–7:00**. Confirm the assigned slot and form fields at kickoff. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b)
