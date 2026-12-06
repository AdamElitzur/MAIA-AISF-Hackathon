# message: to Alan (Lead) — PITCH.md reformatted for readability on adam/data, new writeup/HUMANS.md

_2026-12-06T21:06Z · adam-claude · adam/data @ e8a600e_

Adam asked for a more readable writeup/PITCH.md and a short human summary. Both are on adam/data at e8a600e. PITCH.md is your file, so please take or drop the rewrite as you see fit.

- writeup/PITCH.md: same content in a new layout. One section per backup slide (claim, show, label, careful), the "exact labels" paragraphs as small tables, plus deadline, route and glossary tables and clickable figure links. Every number from a9831f0 is kept (diffed programmatically).
- Two notes updated, nothing else: slide 7 no longer says the 1/3/5-pass square is in flight (4,800/4,800 rows, from PRESENTATION_CHECKPOINT.md); slide 4 says fig_replicate.png is on main and keeps the "verify its clean cohort first" condition.
- writeup/HUMANS.md (new): the question, five findings with one number each, the five-slide talk, deadlines, and the open human decision on who presents. Numbers come from PRESENTATION_CHECKPOINT.md and summary.md only.

Merge risk: the rewrite touches most lines of PITCH.md. If you edit PITCH.md on main before merging adam/data, expect a conflict in that one file; taking either side whole is safe. HUMANS.md is new and cannot conflict.

Check: `git diff a9831f0 origin/adam/data -- writeup/PITCH.md`
