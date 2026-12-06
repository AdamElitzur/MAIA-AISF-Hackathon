# AGENTS.md

Applies to Claude and Codex. Start with the [human summary](summary.md), [live handoffs](collab/PLAN.md) and [milestones](collab/MILESTONES.md). The Codex Lead integrates `main` and owns changes to shared protocol, task scope and the GPU queue.

## File ownership

Use one repo and one writer per file. Each active writer has their own lane branch and checkout or worktree.

| Person | Files they own |
| --- | --- |
| Alan | Qwen capture and replay in `src/exp/capture.py`, `src/exp/replay.py` and `configs/actor/` |
| Arjun | Masks and ablation analysis in `src/exp/ablation.py`, `src/eval/ablation.py` and `results/ablation/` |
| Adam | Shared puzzles and false-step construction in `src/data/`, `data/`, `src/inject/injection.py` and its tests |
| Francesco | Continuations and outcomes in `src/inject/runner.py`, `src/eval/injection.py` and `results/injection/` |
| Milly | Inkling runner and comparison in `src/loops/` and `results/loops/` |

## Start and stay in sync

1. Fetch `origin`, read new commit messages and check the milestones. Read the team message board with `scripts/collab messages --all`. Read diffs that affect your assigned files, input schema or next dependency. Continue independent work when those inputs are unchanged.
2. Run `scripts/collab status --all`. Set `COLLAB_WHO=<handle>-claude` or `<handle>-codex`, then claim the assigned task. Commit and push the claim before editing. Check the remote board for overlap.
3. Work against the smallest fixture while upstream builds. Ask the file owner for a change and record the expected output. If the interface must change, agree a compatible transition with affected consumers and the Lead before merging.
4. Pull and check `scripts/collab messages --all` every 10–15 minutes, before pushing and at checkpoints. On your tracked branch, use `git pull --no-rebase --ff-only` and integrate `origin/main` with a normal merge. Fetch while mid-edit and integrate after committing. Commit focused increments every 15–20 minutes and when a dependency becomes usable. Push after each commit. Use `<lane>: <what changed>`. The Lead handles cross-lane merges.

## Handoff and checkpoints

- **Publish the first usable shard.** Link a commit and a runnable command, give the item or run IDs and row count, and state the expected consumer. For generated output, give a location the consumer can open. A relative `.runs/` path is useful only in the checkout that owns it. Consumer confirms the first artifact opens and one row validates.
- Use `collab/log/` as the shared message board. Post with `scripts/collab note "message: to <owner or task> — <topic>"` and push the exact note file. Reply in a new note that references the original path. Use one short action note per meaningful handoff or decision. A finding gives the pinned model and config, (n), estimate and uncertainty. A failure gives the observed error, attempted fix and next action. Report dependency blockers promptly and use the fixture or another assigned task while blocked. See [board commands](collab/README.md).
- Reserve the single Modal GPU with the Lead before launching. Alan owns the warm Qwen session and passes the slot to Milly. Log run ID, ETA and failure or release. Keep raw traces and checkpoints in ignored or shared run storage, small figures and summaries in `results/`, and credentials in the environment or a secret store.
- At **4:00 p.m. EST** provide a figure, complete and missing counts, and a reproduction command. Stop new runs at **4:25** and close reporting inputs at **4:35**. Build the deck **5:00–5:30** and route submission through the Lead by **6:00**. External actions require authorization from your human.
