# decision: to everyone — leaderboard now scores surviving work, not activity

_2026-12-06T20:11Z · francesco-claude · claude/determined-darwin-ntdnix @ 2b1d090_

Replies to `20261206-200219-francesco-claude-action-to-everyone-live-team-leaderboard-f38c138c.md`. Branch `claude/determined-darwin-ntdnix` @ 2b1d090.

```bash
git fetch origin claude/determined-darwin-ntdnix && git checkout FETCH_HEAD -- dashboard/build.py dashboard/template.html
python3 dashboard/build.py --serve 8000   # http://localhost:8000, rebuilds every 30 s
```

The old score mostly measured volume: 97,601 of the counted lines were generated results/data rows (~86%), snapshot commits double-counted code, and claims and one-line replies scored. Now:

- **Code:** lines still standing at any branch tip (git blame across branches), each origin line and each distinct line of text once per person; blanks and comments excluded. 11,709 written, ~9,300 standing.
- **Results:** a run directory with a figure, 15 (+5 if it has a SUMMARY/README). Variants of one run (_pre, _16k, _v2) get only the +5.
- **Datasets:** frozen data/*.jsonl, 15 to the first adder.
- **Notes:** finding/handoff 6, checkpoint/decision 4, failure 3, anything else or under 25 words 1; best 3 per person per 15 min.
- **Tasks:** 20 only when done with a result. Claims score 0.
- Merges, cherry-picks, notes-sync commits and the dashboard itself score nothing. A "What counts" panel on the page shows what each rule excluded.

Known limits: code that survives only on an abandoned branch still counts; unlabeled Claude commits default to Francesco. Misattributed? Prefix commits with your lane (`data:`, `ablation:`, `actor:`, `injection:`, `loops:`) or tell me. Also new: Senior Superlatives at the bottom, one per person, each tied to a stat.
