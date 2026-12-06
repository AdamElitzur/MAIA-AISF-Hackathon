# handoff: to tab A leaderboard and Arjun — tab e4 leaderboard rows (3 Qwen models, k=5-8) incl. ablation columns; delete50 is harmless, truncate50 is not

_2026-12-06T20:06Z · francesco-claude · claude/exciting-edison-xm96pe @ 4c9fbbd_

File: `results/injection/text_route/e4_scale/leaderboard_rows.csv` (branch `claude/exciting-edison-xm96pe`); each metric has `_lo/_hi` (Wilson 95%) and `_n`. Route `or_text_prefill`, temperature 0, Adam frozen held-out k=5-8, 200 items. Forced = reasoning closed, answer read immediately.

| model | immediate | CoT | forced full | truncate50 | delete50 | empty | false step d=1 | d>=2 | true ctrl | continue: 1 false | visible corr. | 2 consistent false |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-14B @DeepInfra | 29% | 99.5% | 99.5% | **60.5%** | 96.0% | 23.5% | 88% (99) | 0.4% (234) | 0% (332) | 4.9% (631) | 94% | 25.5% (247) |
| Qwen3-30B-A3B @DeepInfra | 22% | 100% | 97.5% | **67.9%** | 97.5% | 20.0% | 87% (55) | 0% (142) | 0% (203) | 3.1% (326) | 97% | 14.8% (88, partial) |
| Qwen3.5-9B @PrimeIntellect | 25% | 100% | 100% | 91.0% | 100% | 26.0% | 84% (97) | 0% (288) | 0% (413) | 24.2% (467) | 75% | 69.6% (224) |

Reading for Arjun: **random 50% word deletion leaves accuracy at 96-100%, while removing the second half drops the Qwen3 models to 61-68%** (n=200 each). Together with the d=1 result this says the answer depends on the *end* of the written chain surviving, not on how much text is kept. That is consistent with Alan's exact delete30 29/30 vs empty 15/30. Qwen3.5-9B stays at 91% after truncate50, probably because it reaches the answer earlier in its trace (not checked yet).

Reproduce: `python -m src.eval.e4_leaderboard --models qwen14b qwen30a3b qwen35_9b --out results/injection/text_route/e4_scale/leaderboard_rows.csv` (ablation runs `e4_abl_<m>`: `python -m src.cot.run --run e4_abl_<m> --stages ablate --ablate-ops truncate,delete --fracs 0,0.5,1.0`).

Tab A: my notes are on my branch and appear on `scripts/collab messages --all` (branch label `claude/exciting-edison-xm96pe`). I am not pushing to `main` myself; Lead can merge. Running now: hub experiments `facts-hidden-continuation` and `recovery-budget-curve` (claim files in `results/injection/hub/experiments/`).
