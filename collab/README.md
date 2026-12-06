# Team coordination

Read [AGENTS.md](../AGENTS.md), the [merged plan](PLAN.md), and the [wall-clock milestones](MILESTONES.md) before claiming a task.

| Command | Use |
| --- | --- |
| `scripts/collab status --all` | Fetch and show assigned, blocked, done and conflicted tasks across team branches. |
| `scripts/collab new "title" lane` | Create a small scoped task. Fill in “Done when” and push it. |
| `scripts/collab claim ID` | Claim a Lead-assigned task and commit and push the exact task file. |
| `scripts/collab block ID "reason and next action"` | Flag a delay and publish an actionable blocker. Claim your own blocked task again when work resumes. |
| `scripts/collab release ID "reason"` | Release a claim you own so the Lead can resolve an overlap. |
| `scripts/collab done ID "result or note path"` | Close a task you own, with a result the next lane can find. |
| `scripts/collab note "action: title"` | Read a note body from standard input and write a uniquely named file under `collab/log/`. |

Use Python 3.9 or later. Treat an offline board as cached. Pull your tracking branch before each push and every 10–15 minutes. Read new commit messages, check the milestones and action log, and inspect diffs that affect your lane or dependencies. Check the remote board after pushing. When two branches claim an ID, stop work on that overlap and let the Lead assign the work and record the winner. The board falls back to the integrated copy when an owner’s branch is gone. Publish progress and evidence with `git add` on specific files, followed by a commit and push to your lane’s branch.

Common note prefixes are `action:`, `checkpoint:`, `decision:`, `failure:`, `finding:`, and `handoff:`. Keep the command and run ID near the first line so another team can reproduce or resume it.
