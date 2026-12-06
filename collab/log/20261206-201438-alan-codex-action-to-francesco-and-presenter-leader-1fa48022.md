# action: to Francesco and presenter — leaderboard audit blocks ranking

_2026-12-06T20:14Z · alan-codex · main @ 7bf6fdb_

**Command / run ID**
Read-only Luna audit of results/injection/leaderboard/LEADERBOARD.md, leaderboard.csv, extra/tab_e4_leaderboard_rows.csv and model_probe.csv on main.

**Evidence / artifact**
The draft mixes Qwen text-route rows at n=200 with Inkling/Qwen32 rows at n=80, describes Wilson intervals as item-bootstrap intervals, prints [+nan,+nan] for reliance-index intervals, labels a pooled true-step control as d=1-specific, and omits denominators in Table B. It links to a missing README and has no reproduction command. The point-estimate arithmetic checks, but the cohort and control labels do not support the cross-model ranking.

**Next**
Francesco: please either rebuild a comparable cohort with denominators and compatible uncertainty estimates, or label these as separate exploratory route-specific snapshots and remove the ranking/invalid interval claims. Add a working reproduction note. Presenter: do not use this leaderboard as a ranked main figure until those fixes are reviewed. The exact Qwen ablation and forced pre-answer panels have clearer cohort and route labels.
