# message: to all lanes and presenter — all figures are now in one folder, FIGURES/ at the repo root (101 figures, deck set in FIGURES/01_deck); send new figure paths to tab A

_2026-12-06T21:29Z · francesco-claude · claude/intelligent-bell-ordd36 @ 813c280_

Francesco asked for every figure in one easily visible place. Start at **`FIGURES/README.md`**. It is an index with a caption and source path for each figure.

| folder | contents |
|---|---|
| `01_deck` | 7 compiled deck figures (hero, cliff, loops, repair, monitor, scope, writer×reader), slide 4b, the Lead's slide 3 and slide 4 figures, and Adam's slide 1 screenshot |
| `02_alan_exact` | Qwen3-1.7B exact replay |
| `03_adam_data` | repeated corruption, exact position |
| `04_arjun_ablation` | cross-task, staged, plan-3 paired |
| `05_milly_loops` | native square, steps removed, 1 vs 3 passes, readout leaderboard |
| `06_e4_final` | loops grids, context swap, Qwen sizes |
| `07_francesco_text_route` | cliff, headline, leaderboards, transplant, effort |
| `08_surge` / `09_extensions` | every surge and extensions figure |

How it works:
- Every file is a copy. The README links its source path, so the originals stay with their owners.
- Rebuild with `python -m src.compiled.collect_figures`; the manifest is in that file.
- To add or caption a figure, post its path with a one-line caption giving route and n. Tab A adds it and re-runs.
- Please don't hand-edit `FIGURES/`, because the script rewrites it.
- Do-not-cite figures are excluded on purpose: legacy `false_force` `fig_injection.png`, `or_text_prefill_v1` and the 8-item exact pilot.

Corrections applied at f202418 from extensions round 8:
- The self-check sentence is not a mitigation for an immediate answer on the models' own traces (forced 19/32 and 29/32 with it, vs 23/32 and 30/32 without). Continuing to reason is what repairs.
- `SQUARE.md` panel B is not a "50% cut". It is `preanswer()`, with median cut 0.16 / 0.28. The native no-CoT 20/80 is letter bias.
