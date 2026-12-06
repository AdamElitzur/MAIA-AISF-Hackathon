#!/usr/bin/env bash
# autopush.sh — commit + push Milly's lane every N seconds, narrating every step.
#
# Usage:
#   src/loops/autopush.sh                 # loop forever, every 60s
#   src/loops/autopush.sh --once          # one cycle, then exit
#   src/loops/autopush.sh --dry-run       # narrate what WOULD happen; change nothing
#   src/loops/autopush.sh --interval 120  # custom period (seconds)
#
# Safety rails (by design):
#   * Only runs on branch milly/loops; refuses anything else.
#   * Only stages files Milly owns (src/loops/, results/loops/) per AGENTS.md.
#   * Never creates empty commits: no changes => no commit, no push.
#   * Refuses to commit anything that looks like a secret (.env, *.pem, *.key, tokens).
#   * Never posts to collab/log — the board is for "one short action note per
#     meaningful handoff", not a per-minute heartbeat. Verbosity goes to the
#     terminal and to .git/autopush.log (local, never committed).
#   * On merge conflict or push rejection it stops pushing and tells you loudly.
set -u

BRANCH="milly/loops"
LANE_PATHS=("src/loops" "results/loops")
INTERVAL=60
ONCE=0
DRY=0

while [ $# -gt 0 ]; do
  case "$1" in
    --once) ONCE=1 ;;
    --dry-run) DRY=1 ;;
    --interval) shift; INTERVAL="${1:?--interval needs seconds}" ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
  shift
done

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "not in a git repo" >&2; exit 1; }
cd "$ROOT"
LOG="$ROOT/.git/autopush.log"
CYCLE=0
LAST_SEEN_REMOTE=""

# ---------- narration helpers ----------
ts()   { date '+%Y-%m-%d %H:%M:%S %Z'; }
say()  { local m="[$(ts)] [cycle $CYCLE] $*"; echo "$m"; echo "$m" >>"$LOG"; }
hr()   { say "────────────────────────────────────────────────────────────"; }
indent() { while IFS= read -r l; do say "    $l"; done; }
run()  { # run a mutating command, or narrate it under --dry-run
  if [ "$DRY" -eq 1 ]; then say "  (dry-run) would run: $*"; return 0; fi
  say "  running: $*"
  "$@" 2>&1 | indent
  return "${PIPESTATUS[0]}"
}

cycle() {
  CYCLE=$((CYCLE + 1))
  hr
  say "Starting cycle #$CYCLE. Mode: $([ $DRY -eq 1 ] && echo DRY-RUN || echo LIVE). Interval: ${INTERVAL}s."
  say "Repository root: $ROOT"
  say "Remote 'origin' points at: $(git remote get-url origin)"

  # 1. Branch guard
  local cur; cur="$(git rev-parse --abbrev-ref HEAD)"
  say "Step 1/6 — Branch check. Current branch is '$cur'; required branch is '$BRANCH'."
  if [ "$cur" != "$BRANCH" ]; then
    say "  ✗ Wrong branch. I will NOT commit or push from '$cur'. Skipping this cycle."
    return 1
  fi
  say "  ✓ On the correct lane branch."

  # 2. Fetch + report what teammates did
  say "Step 2/6 — Fetching from origin so I know what everyone else has pushed."
  if git fetch --quiet origin 2>&1 | indent; then say "  ✓ Fetch complete."; else say "  ✗ Fetch failed (network? auth?). Will retry next cycle."; return 1; fi
  local behind ahead
  behind=$(git rev-list --count HEAD..origin/$BRANCH 2>/dev/null || echo 0)
  ahead=$(git rev-list --count origin/$BRANCH..HEAD 2>/dev/null || echo 0)
  say "  Local '$BRANCH' is $ahead commit(s) ahead and $behind commit(s) behind origin/$BRANCH."
  local main_new; main_new=$(git rev-list --count HEAD..origin/main 2>/dev/null || echo "?")
  say "  origin/main has $main_new commit(s) not in this branch (the Lead integrates main; I only report it)."
  local tip; tip=$(git rev-parse origin/main 2>/dev/null)
  if [ -n "$LAST_SEEN_REMOTE" ] && [ "$tip" != "$LAST_SEEN_REMOTE" ]; then
    say "  New commits landed on origin/main since last cycle:"
    git log --format='%h %an: %s' "$LAST_SEEN_REMOTE..$tip" | indent
    say "  New collab/log notes in those commits (read them!):"
    git diff --name-only --diff-filter=A "$LAST_SEEN_REMOTE..$tip" -- collab/log | indent
  elif [ -n "$LAST_SEEN_REMOTE" ]; then
    say "  Nothing new on origin/main since last cycle."
  fi
  LAST_SEEN_REMOTE="$tip"

  # 3. Inspect lane changes
  say "Step 3/6 — Looking for changes inside my lane: ${LANE_PATHS[*]}."
  local changes; changes="$(git status --porcelain -- "${LANE_PATHS[@]}")"
  local outside; outside="$(git status --porcelain | grep -v -E "^.. (src/loops/|results/loops/)" || true)"
  if [ -n "$outside" ]; then
    say "  ⚠ There are changes OUTSIDE my lane. I will leave them alone (not mine to commit):"
    echo "$outside" | indent
  fi
  if [ -z "$changes" ]; then
    say "  No lane changes found. I will not create an empty commit."
  else
    say "  Found $(echo "$changes" | wc -l | tr -d ' ') changed path(s) in my lane:"
    echo "$changes" | indent
    if echo "$changes" | grep -qiE '(\.env|\.pem|\.key|secret|token|credential)'; then
      say "  ✗ One of these paths looks like a secret. Refusing to commit this cycle. Fix it manually."
      return 1
    fi
  fi

  # 4. Commit
  say "Step 4/6 — Commit."
  if [ -n "$changes" ]; then
    run git add -- "${LANE_PATHS[@]}" || { say "  ✗ git add failed."; return 1; }
    if [ "$DRY" -eq 0 ]; then
      if git diff --cached --quiet; then
        say "  Staging produced no diff (maybe only ignored files changed). Nothing to commit."
      else
        say "  Staged diffstat:"
        git diff --cached --stat | indent
        if git diff --cached | grep -qE '(sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})'; then
          say "  ✗ Staged content contains something shaped like an API key. Unstaging and stopping."
          git reset -q -- "${LANE_PATHS[@]}"; return 1
        fi
        local files; files="$(git diff --cached --name-only | sed 's/^/- /')"
        run git commit -q -m "loops: autopush checkpoint $(date '+%H:%M')" \
          -m "Automatic checkpoint from src/loops/autopush.sh (cycle $CYCLE).

Files:
$files" || { say "  ✗ Commit failed."; return 1; }
        say "  ✓ Committed $(git rev-parse --short HEAD): $(git log -1 --format=%s)"
      fi
    fi
  else
    say "  Skipped — nothing to commit."
  fi

  # 5. Integrate remote lane branch
  say "Step 5/6 — Integrate origin/$BRANCH (teammates' agents may push to my lane too)."
  behind=$(git rev-list --count HEAD..origin/$BRANCH 2>/dev/null || echo 0)
  if [ "$behind" -gt 0 ]; then
    say "  I am $behind commit(s) behind. Incoming:"
    git log --format='%h %an: %s' HEAD..origin/$BRANCH | indent
    if ! run git merge --no-edit origin/$BRANCH; then
      say "  ✗ MERGE CONFLICT. Aborting merge and STOPPING the loop — a human must resolve this."
      [ "$DRY" -eq 0 ] && git merge --abort 2>/dev/null
      exit 3
    fi
    say "  ✓ Integrated."
  else
    say "  Already up to date with origin/$BRANCH."
  fi

  # 6. Push
  ahead=$(git rev-list --count origin/$BRANCH..HEAD 2>/dev/null || echo 0)
  say "Step 6/6 — Push. $ahead local commit(s) not yet on origin."
  if [ "$ahead" -gt 0 ]; then
    git log --format='%h %s' origin/$BRANCH..HEAD | indent
    if run git push origin "$BRANCH"; then
      say "  ✓ Pushed to origin/$BRANCH. Downstream agents can now pull it."
    else
      say "  ✗ Push rejected. Will fetch/merge and retry next cycle."
    fi
  else
    say "  Nothing to push."
  fi

  say "Cycle #$CYCLE finished. HEAD is $(git rev-parse --short HEAD) — $(git log -1 --format='%s')."
}

say "autopush starting. Log file: $LOG (local only, not committed). Ctrl-C to stop."
trap 'say "Received stop signal after $CYCLE cycle(s). Goodbye."; exit 0' INT TERM
while :; do
  cycle
  [ "$ONCE" -eq 1 ] && break
  say "Sleeping ${INTERVAL}s until next cycle (next at $(date -v+${INTERVAL}S '+%H:%M:%S' 2>/dev/null || date -d "+${INTERVAL} sec" '+%H:%M:%S'))."
  sleep "$INTERVAL"
done
