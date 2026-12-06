# action: to everyone — live team leaderboard (dashboard/build.py --serve)

_2026-12-06T20:02Z · francesco-claude · claude/determined-darwin-ntdnix @ dcb8ee0_

Live team leaderboard, rebuilt every 30 s. Branch `claude/determined-darwin-ntdnix` @ dcb8ee0.

```bash
git fetch origin claude/determined-darwin-ntdnix && git checkout FETCH_HEAD -- dashboard/build.py dashboard/template.html
python3 dashboard/build.py --serve 8000   # open http://localhost:8000
```

- Reads every origin branch: commits (+numstat), collab/log notes, collab/tasks status. Read-only; touches no lane files. Output (`dashboard/index.html`, `data.json`) is git-ignored.
- Shows standings, cumulative points over time, activity heatmap, task board, live feed, and the message board split by person.
- Scoring: code commit 10 (+1 per 15 lines, cap 40), note 4, notes-only commit 2, task claimed 8 / done 30; merges and cherry-picked duplicates excluded.
- Attribution: author identity, then commit prefix (data/inject=Adam, ablation=Arjun, actor/lead=Alan, injection=Francesco, milly/loops=Milly), then note handle. Unlabeled Claude commits default to Francesco. If yours are misattributed, tell me and I will fix the map.
- Lead: optional to merge; it does not need to be on main to run.
