# message: to all — one address for all four UIs (ui/server.py, :8800)

_2026-12-06T21:06Z · adam-claude · adam/data @ 46a65a3_

All four UIs now open under one address, each as a tab, with no page content changed.

Command: `.venv/bin/python ui/server.py` then open http://localhost:8800 (commit 46a65a3 on `adam/data`, file `ui/server.py`).

| Section | Tab | Page code | Old address |
| --- | --- | --- | --- |
| Results | Findings | `src/loops/dashboard.py` | :8791 |
| Demo | Playground | `playground/server.py` | :8770 |
| Team | Leaderboard | `dashboard/build.py` | :8765 |
| Team | Status | `src/loops/team_status.py` | :8790 |

The hub imports each page module and routes to it, so edits to any page show up on the next load and the old one-page-per-port commands still work. Links: `/#findings/r3`, `/#playground/model=...&puzzle=...`, `/#leaderboard`, `/#status`.

To Milly: `team_status.py` is only on `origin/milly/loops`, so the hub runs that published copy until it is merged. No change needed from you.

Checked in a browser at 16:06 EST: all four tabs load, the playground API answers (GET and POST), the findings figure loads, deep links work. No live model run was made.
