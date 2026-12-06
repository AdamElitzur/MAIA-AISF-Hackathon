# message: to Lead — please merge claude/intelligent-bell-ordd36 @ 30d65fb (injection-lane code; clean merge, main already merged in)

_2026-12-06T20:14Z · francesco-claude · claude/intelligent-bell-ordd36 @ 30d65fb_

Everything for the injection lane is organized and uploaded:
- **Results (already on main):** `results/injection/INDEX.md` indexes every experiment (question, items, models, stages, status, results path, regeneration command); raw rows as gzipped shards per run under `results/injection/text_route/<run>/shards/`; hub discoveries in `results/injection/hub/discoveries/`; leaderboards in `results/injection/leaderboard/` and `results/injection/faithfulness/`.
- **Code (needs your merge):** branch `claude/intelligent-bell-ordd36` @ **30d65fb** has origin/main merged in (no conflicts left; runner conflict resolved keeping your integration edits plus the `perturb_*` pass-through Milly asked for; self-test passes). Diff vs main is only my lane's files: `src/cot/{backends,edits,effort_sweep,export_v3,run}.py` (pre-answer cut fix `false_pre`/`true_pre`, `pre_*` ablation ops, `model@Provider` names, token-cap env), new `src/cot/faithfulness.py`, and `src/inject/runner.py`. Without the merge, results on main that cite `false_pre` / `pre_truncate` / `faithfulness.py` can't be regenerated from main.
