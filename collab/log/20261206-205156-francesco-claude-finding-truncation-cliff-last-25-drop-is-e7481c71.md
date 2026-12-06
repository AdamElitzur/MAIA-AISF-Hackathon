# finding: truncation cliff — last-25% drop is -42pp (Inkling) / -49pp (Qwen), ends AT the no-CoT floor, not below

_2026-12-06T20:51Z · francesco-claude · claude/intelligent-bell-ordd36 @ 7cde946_

Command: `python -m src.eval.cliff` -> results/injection/cliff/{CLIFF.md,cliff_table.csv,fig_cliff.png,fig_cliff.pdf}. Text route (OpenRouter prefill), Inkling 2 Mini@PrimeIntellect (n=80 items), Qwen3-32B@DeepInfra (n=79), Adam k=5-8. Runs: .runs/fine_trunc_*, abl_pre_*, floor from lb_* no_cot. Null preds excluded (counts in table). Item bootstrap, 4000 draws, seed 0.
- p=0 acc 97% both. No-CoT floor: Inkling 44% [34,55], Qwen 32% [22,42].
- Truncate p=0.25: Inkling 55% (-42 pp vs p=0), Qwen 48% (-49 pp). p=1.0: 44% / 32%, i.e. exactly the floor (+0 pp [-6,+6] / [-10,+9]). Never significantly below the floor (Qwen p=0.5: -3 pp [-14,+7]).
- Smallest tested p significantly below p=0 (paired CI): truncate Inkling 0.1 (-14 pp, ~14 words), Qwen 0.02 (-12 pp, ~4 words). Random delete: both 0.75 (-18 / -20 pp); delete p=0.5 not significant.
- Qwen is on the floor by p=0.5 (28%); Inkling reaches it only at p=1.0 (51% at 0.5, 47% at 0.75). Truncate vs delete at same fraction differs hugely; at equal words removed (A' panel) delete still far milder.
- By k: Inkling k=5 stays ~100% to p=0.5; k=6-8 fall to 33-47% by p=0.25. n=20/k, wide CIs.
Caveats: coarse grid above 0.25; parse-fail exclusion non-random (Inkling run-on after letter); single seed; prefill not exact replay.
