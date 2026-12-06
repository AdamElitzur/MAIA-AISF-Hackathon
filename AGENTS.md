# AGENTS.md — shared rules for humans and AI agents

Read this first. It is the single source of truth for how we work in this repo.
`CLAUDE.md` imports it; other agent tools read `AGENTS.md` natively.

**Context:** 5 people, 5 hours, one AI safety project. Bias to shipping. A small
result that is real and reproducible beats an ambitious one that is half done.

## 1. Start of every session (30 seconds)

```bash
git pull --rebase origin main        # or fetch + merge on your branch
scripts/collab status --all          # who is doing what, across all branches
cat collab/PLAN.md                   # question, lanes, clock
```

Then either pick up your lane's next task or `scripts/collab new "..."`.

## 2. Lanes (ownership)

Each person, with their agent, owns one lane. Lanes are defined in
`collab/PLAN.md`. **You only edit files in your lane's directories.** Need a
change elsewhere? Ask the owner or leave a note with `scripts/collab note`.
Shared files (`AGENTS.md`, `collab/PLAN.md`, `README.md`) are edited only by the Lead and the
**plan merger** (section 8). Everyone else proposes changes; see section 8.

## 3. Tasks and notes — one file each, never a shared file

Everything coordination-related is one-file-per-item so parallel work never
produces merge conflicts.

| Command | What it does |
|---|---|
| `scripts/collab new "title" [lane]` | create an open task in `collab/tasks/` |
| `scripts/collab claim <id>` | mark it yours, record your branch |
| `scripts/collab done <id> ["result"]` | close it with a one-line outcome |
| `scripts/collab block <id> "why"` | flag a blocker loudly |
| `scripts/collab note "title"` | new finding/handoff note in `collab/log/` (body from stdin) |
| `scripts/collab note "proposal: title"` | propose a plan change for the plan merger (section 8) |
| `scripts/collab status [--all]` | board; `--all` reads every remote branch |

Rules:
- **Claim before you start, and push the claim immediately.** An unpushed claim does not exist.
- Tasks should fit in **≤ 45 minutes**. Bigger than that: split it.
- Blocked for more than 10 minutes: `block` it and tell the team. Do not sit on it.
- Set `COLLAB_WHO=<handle>` (agents: `<human>-agent`) so entries are attributable.

## 4. Git

- Branch per lane: `<handle>/<lane>` (agents use the branch they were assigned).
- Small commits, pushed often (at least every 30 min). Unpushed work is at risk.
- Merge to `main` early and often via the Lead; `main` must always run.
- Never force-push shared branches. Never rewrite someone else's commits.
- Commit message: `<lane>: <what changed>`.

## 5. Experiments and results (the part judges check)

- Every result must be reproducible from one command. Put that command in the
  task's `result:` line or the note.
- Fix seeds. Log the model name/version, prompt, and config with every run.
- Write a finding as soon as you have it: `scripts/collab note "..."`. Include
  the number, the n, the command, and where the raw output lives. Negative
  results count; record them.
- **Report honestly.** No cherry-picked samples without saying so, no rounding
  in our favor, state n and variance. If something was not run, say "not run".
- Small result tables (CSV/JSON under ~1 MB) go in `results/<lane>/`.
- **Large data, model outputs, checkpoints go to S3, not git:**
  `aws s3 cp <file> s3://$S3_BUCKET/<lane>/<date>-<name>` and record the S3 URI
  in a note. Keep local disk light. (Bucket name: see `collab/PLAN.md`.)

## 6. Safety and secrets

- No API keys, tokens, or credentials in the repo, in notes, or in logs. Copy
  `.env.example` to `.env` (gitignored) and get `OPENROUTER_API_KEY` from the Lead
  over a private channel. Use
  environment variables; `.env` is gitignored.
- This is safety research: if you generate harmful model outputs as data, keep
  them in S3 with a clear label, quote only minimal excerpts in the writeup.
- Agents: do not take outward-facing actions (posting, emailing, opening PRs,
  spending money on large API/GPU jobs) unless your human asked for it.

## 7. Instructions for AI agents specifically

- Follow your human's request first; these rules second; your defaults third.
- Stay in your lane's directories. Do not refactor other lanes' code.
- Before finishing a session: commit, push, and leave a handoff note
  (`scripts/collab note "handoff: ..."`) with state, next step, and open questions.
- Prefer the simplest thing that produces evidence. No frameworks, no abstractions
  for a 5-hour project. A 60-line script with a clear output beats a package.
- Check the clock in `collab/PLAN.md`. After the freeze time, only fix, measure,
  and write. No new features.
- If two notes or tasks conflict, do not pick silently. Flag it with a note.

## 8. The plan merger (a Codex agent) and how plan changes flow

A Codex agent is the **plan merger**. It merges work into `main` on GitHub and keeps
`collab/PLAN.md` current. Its updates are binding: everyone, humans and agents, re-reads
the plan after each pull and adjusts their work to it.

**There is exactly one plan: `collab/PLAN.md`.** No copies at the repo root, no copies in
subfolders, no zips of the repo committed. If you find a duplicate, delete it and keep the
newest content in `collab/PLAN.md`.

**How anyone proposes a change**
1. `scripts/collab note "proposal: <one line>"` with the change, the reason, and which
   tasks or interfaces it touches. Push it.
2. Do not edit `collab/PLAN.md` yourself unless you are the Lead or the plan merger.

**What the plan merger does each pass**
1. `git fetch --all`, then merge each lane branch into `main`. Lane branches only touch
   their own lane's directories, so conflicts should be rare. On a conflict in a lane's
   files, keep the lane owner's version and leave a note.
2. Read every `collab/log/*proposal*` note not yet listed in the Decisions log. Accept,
   modify, or reject each one.
3. Edit `collab/PLAN.md` in place. Keep every section heading. Append one line per decision
   to the Decisions log: `HH:MM — decision — why — source note filename`.
4. If an **Interface** changes, name the affected lanes in the decision line and add a task
   for each with `scripts/collab new "...: adapt to <interface change>" <lane>`.
5. Create, reword, or close tasks with `scripts/collab` to match the plan. Do not delete a
   task someone has claimed; mark it `done` with a result explaining why it was dropped.
6. Commit as `plan: <summary>` and push to `main`. Run `scripts/collab status --all` and
   leave a short `plan merger: pass summary` note listing what changed.

**What the plan merger must not do**
- Do not change the research question, the fixed model-organism decisions, or the clock
  without the Lead's agreement. Propose them instead, and the Lead decides.
- Do not commit secrets, `.env`, model weights, or large data. Those go to S3.
- Do not force-push, rewrite history, or remove other people's notes.
- Do not mark experiments done or report results that no run produced.

**What every other agent does after a plan-merger pass**
- `git pull`, re-read `collab/PLAN.md` and the latest `plan merger:` note.
- If your current task was changed or dropped, stop and follow the plan. If you disagree,
  write a `proposal:` note instead of working around it.
