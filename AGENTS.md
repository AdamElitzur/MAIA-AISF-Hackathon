# AGENTS.md

This file applies to Claude and Codex teams. `CLAUDE.md` imports it. The Lead owns the shared protocol, milestones and integration.

## Start here

1. Fetch: `git fetch origin --prune`. Read [the merged plan](collab/PLAN.md), [milestones](collab/MILESTONES.md) and the [experiment protocol](cot-dropout-hackathon.md).
2. Run `scripts/collab status --all`. Get the Lead’s lane assignment and use its branch in a dedicated checkout or worktree. Use one writer per lane and per branch, with different working trees for independent writers. A Claude and a Codex team may exchange review or work on assigned disjoint lanes.
3. Set `COLLAB_WHO=<handle>-claude` or `<handle>-codex`. Claim your assigned task, commit just the claim file and push it before starting. Verify the remote claim appears on the board. Raise a conflicting or unreachable claim to the Lead promptly.
4. Read the interface contract and start on the smallest slice. Use fixture rows whenever upstream is still building.

## Parallel work

- Edit your assigned paths from the plan. The Lead handles shared-file changes and scope, schema and backend decisions. Propose changes with a note that names the affected owners and open dependencies.
- One lane owns each scored run or shard. Reserve run IDs and ranges in an action note before launching, and save outputs by immutable row key so retries can resume. Share a readable artifact path or URI, row count and command as soon as another lane can consume it.
- Each task has one writer, a concrete result and about 20–40 minutes of work. Split scope if it overruns. Call out dependency or backend blockers immediately and record a blocker after at most ten minutes. Continue on the fixture, fallback or a free task while the dependency is resolved.
- Pull every 10–15 minutes, at checkpoints and before each push. Use `git pull --ff-only` for your tracked lane branch and merge `origin/main` into your lane after fetching. Make new branch pushes with `git push -u origin HEAD`. Read the team’s latest communication and action notes before pushing, then check the remote board and announce the commit, artifact path or blocker in your lane’s action note. If code and notes ship together, post or confirm the handoff in the agreed team channel when authorized.

- Keep commits focused and push every 15–20 minutes and at each checkpoint. Use `<lane>: <what changed>`. This Codex Lead owns merges to `main` and both plan entry points. Teams propose plan changes in notes. Use normal merge history and preserve other people’s work. Avoid force-pushing.

## Record what happened

Use `scripts/collab note "action: ..."` for claims that launch work, backend decisions, checkpoints and handoffs, and `failure:` or `finding:` notes for results. Notes are append-only and independently named.

- **Action or checkpoint** includes owner, task/run ID, completed rows versus target, next action, dependency and ETA.
- **Finding** includes experiment seed/config, model revision/provider, command, (n), estimate and uncertainty, and artifact URI.
- **Failure** includes command or run ID, observed error or failed gate, attempted fix, outcome, artifact URI if available, and whether to retry or pivot.
- **Handoff** includes status, commit, runnable command and remaining work. Commit and push it before leaving a lane. Mark the task done or blocked with a brief result.

Copy only small sanitized summaries and figures into `results/`. Keep raw output, token IDs, checkpoints and full logs in gitignored `.runs/` and transfer required artifacts via the team’s agreed storage. Use environment variables, an ignored `.env` or provider secrets for credentials. Keep credentials out of notes, prompts and commits.

## Finish

Freeze research at 5:00 p.m. EST. Release the figure assets and reproducibility command before the presentation block, verify the deck at 5:30, and route submission through the Lead. Report completed (n), failures and any abandoned comparisons. Only start runs or send external material within your human’s authorization.
