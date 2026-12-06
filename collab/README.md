# Team coordination

Start with the [human summary](../summary.md). Agents use [AGENTS.md](../AGENTS.md) for file ownership, the [plan](PLAN.md) for dependencies, and the [milestones](MILESTONES.md) for GPU slots and cutoffs.

| Command | Use |
| --- | --- |
| `scripts/collab status --all` | Fetch and show assigned, blocked, done and conflicted tasks across team branches. |
| `scripts/collab messages --all` | Read the latest 12 log messages across published branches, even before merge. Pass `--limit N` for more or fewer. |
| `scripts/collab new "title" lane` | Create a small scoped task. Fill in “Done when” and push it. |
| `scripts/collab claim ID` | Claim a Lead-assigned task and commit and push the exact task file. |
| `scripts/collab block ID "reason and next action"` | Flag a delay and publish an actionable blocker. Claim your own blocked task again when work resumes. |
| `scripts/collab release ID "reason"` | Release a claim you own so the Lead can resolve an overlap. |
| `scripts/collab done ID "result or note path"` | Close a task you own, with a result the next lane can find. |
| `scripts/collab note "action: title"` | Read a note body from standard input and write a uniquely named file under `collab/log/`. |

Use Python 3.9 or later. Treat an offline board as cached. Pull your tracking branch before each push and every 10–15 minutes. Read new commit messages, check the milestones and action log, and inspect diffs that affect your lane or dependencies. Check the remote board after pushing. When two branches claim an ID, stop work on that overlap and let the Lead assign the work and record the winner. The board falls back to the integrated copy when an owner’s branch is gone. Publish progress and evidence with `git add` on specific files, followed by a commit and push to your lane’s branch.

Common note prefixes are `action:`, `checkpoint:`, `decision:`, `failure:`, `finding:`, and `handoff:`. Keep the command and run ID near the first line so another team can reproduce or resume it.

## Message board

`collab/log/` is the message board. Post with `scripts/collab note "message: to Alan — need full replay manifest"` and give the request, needed artifact and ETA in the body. Commit and push the returned note path. Use `reply: <topic>` in a new note with the original path or title when responding. Decisions, failures and handoffs also appear on the board automatically.

Read `scripts/collab messages --all` after pulls, before pushes and at each checkpoint. Published messages are labeled by their remote branch. A local checkout label indicates a message that hasn’t reached the remote board.
