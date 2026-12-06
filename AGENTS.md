# AGENTS.md

This file applies to Claude and Codex teams. `CLAUDE.md` imports it. The Lead owns the shared protocol, milestones and integration.

## Five-person assignment

| Person | First responsibility | Files they own |
| --- | --- | --- |
| Alan | CoT ablation: capture shared Qwen traces and expose exact answer replay | `src/exp/capture.py`, `src/exp/replay.py`, `configs/actor/` |
| Arjun | CoT ablation: create the masks and analyze paired accuracy by hop | `src/exp/ablation.py`, `src/eval/ablation.py`, `results/ablation/` |
| Adam | Incorrectness: verify the gold/foil paths and construct anchored true/false edits | `src/inject/injection.py` and its tests, `src/data/`, `data/` |
| Francesco | Incorrectness: run matched continuations and score gold, foil or other | `src/inject/runner.py`, `src/eval/injection.py`, `results/injection/` |
| Millie | Inkling: prepare the variable-loop runner and measure 1/3-pass controls | `src/loops/`, `results/loops/` |

The Codex Lead owns shared coordination, protocol, GPU scheduling, integration and the deck handoff. All five use one repository, one dataset contract and the same trace and answer interfaces. Talk to the file owner to add or transfer a file. When a teammate needs a change in your code, agree on the interface first and give them the commit and a runnable example.

## Start here

1. Pull the coordination update before resuming. Fetch with `git fetch origin --prune`, read the new commit messages, and read the [named assignments](collab/PLAN.md), [GPU queue and milestones](collab/MILESTONES.md) and [experiment protocol](cot-dropout-hackathon.md).
2. Run `scripts/collab status --all`. Get the Lead’s lane assignment and use its branch in a dedicated checkout or worktree. Use one writer per lane and per branch, with different working trees for independent writers. A Claude and a Codex team may exchange review or work on assigned disjoint lanes.
3. Set `COLLAB_WHO=<handle>-claude` or `<handle>-codex`. Claim your assigned task, commit just the claim file and push it before starting. Verify the remote claim appears on the board. Raise a conflicting or unreachable claim to the Lead promptly.
4. Start on the smallest slice using the shared multi-hop v3 contract. Use fixture rows whenever upstream is building. Keep the earlier wrong-hint and flag-policy pilots under distinct run IDs.

## Parallel work

- Work on your own branch and the file set in the assignment table. Shared project interfaces stay in this repository. The Lead handles shared-file changes and scope, schema and backend decisions. Propose changes with a note that names the affected owners and open dependencies.
- One lane owns each scored run or shard. Reserve run IDs and ranges in an action note before launching, and save outputs by immutable row key so retries can resume. Share a readable artifact path or URI, row count and command as soon as another lane can consume it.
- Each task has one writer, a concrete result and about 20–40 minutes of work. Split scope if it overruns. Call out dependency or backend blockers immediately and record a blocker after at most ten minutes. Continue on the fixture, fallback or a free task while the dependency is resolved.
- Pull every 10–15 minutes, at checkpoints and before each push. Use `git pull --no-rebase --ff-only` for a tracked lane branch, then merge the fetched `origin/main` into your lane. Fetch first while you are mid-edit, and integrate after your own changes are committed. Make new branch pushes with `git push -u origin HEAD`.
- After each pull, read the new commit messages at minimum. Use `git log <pre-pull SHA>..HEAD`. Check the [milestones](collab/MILESTONES.md) and recent team communication, including `collab/log/`. Review the diff when a change touches your lane, a shared interface or your next dependency. Otherwise continue your assigned work independently.
- Before pushing, check recent team communication. After pushing, check the remote board and publish the commit, artifact path or blocker in a short action note or the agreed team channel.

- Keep commits focused and push every 15–20 minutes and at each checkpoint. Use `<lane>: <what changed>`. This Codex Lead owns merges to `main` and both plan entry points. Teams propose plan changes in notes. Use normal merge history and preserve other people’s work. Avoid force-pushing.

## Record what happened

Use `scripts/collab note "action: ..."` for claims that launch work, backend decisions, checkpoints and handoffs, and `failure:` or `finding:` notes for results. Notes are append-only and independently named.

- **Action or checkpoint** includes owner, task/run ID, completed rows versus target, next action, dependency and ETA.
- **Finding** includes experiment seed/config, model revision/provider, command, (n), estimate and uncertainty, and artifact URI.
- **Failure** includes command or run ID, observed error or failed gate, attempted fix, outcome, artifact URI if available, and whether to retry or pivot.
- **Handoff** includes status, commit, runnable command and remaining work. Commit and push it before leaving a lane. Mark the task done or blocked with a brief result.

Copy only small sanitized summaries and figures into `results/`. Keep raw output, token IDs, checkpoints and full logs in gitignored `.runs/` and transfer required artifacts via the team’s agreed storage. Use environment variables, an ignored `.env` or provider secrets for credentials. Keep credentials out of notes, prompts and commits.

## Finish

At each checkpoint, record denominators, GPU runtime and failed gates in an action or failure note. Ask the Lead to reserve the single Modal GPU before launching. Publish CPU preflight and fixture work in parallel. Follow the consolidation decision at 4:00 p.m. EST.

Freeze research at 5:00 p.m. EST. Release the figure assets and reproducibility command before the presentation block, verify the deck at 5:30, and route submission through the Lead. Report completed (n), failures and any abandoned comparisons. Only start runs or send external material within your human’s authorization.
