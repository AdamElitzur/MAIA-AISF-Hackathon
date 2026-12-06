# message: to Lead / presenter — 4:00 PACKAGE from the injection lane (everything on main, one link each)

_2026-12-06T20:53Z · francesco-claude · claude/intelligent-bell-ordd36 @ 896c2b6_

**Team summary:** `results/SHARED_RESULTS.md` (tab e4, single writer). **Story in one sentence:** *Models read their answer off the last thing they wrote, not off the reasoning as a whole: corrupt or cut the final written step and the answer follows (Qwen 75-86%, exact Qwen3-1.7B 12/22); corrupt or delete anything earlier and it barely moves (≤2%). Inkling, a looped model, resists, and Milly's native run shows why: the same partial text read at 3 loop passes gives 57/80, at 1 pass 31/80.*

| panel | figure | headline numbers | route / cohort |
|---|---|---|---|
| main | `results/injection/headline/fig1_last_step.png` | false last step -> foil: Qwen3-32B 81.7% (350 items; 86% leak-filtered), Inkling 25.4% (331; 28%), exact Qwen3-1.7B 12/22; earlier steps / controls <1% | text + exact; Adam + synthetic k2-8 |
| 2 | `results/injection/cliff/fig_cliff.png` | truncating the END: Qwen drops from the last 2% (~4 words), Inkling from 10%; both hit the no-CoT floor (32% / 44%), never below; random deletion of 50% keeps 93-96% | text; Adam k5-8, 80 items |
| 3 | `results/injection/loops_square/fig_square.png` (panel B) | Milly native: 3-pass text read at 3 passes 57/80, at 1 pass 31/80 (chance 20); full 1/3/5 square landing ~4:10 | exact; Inkling varloop |
| 4 | `results/injection/transplant/fig_transplant.png` | reasoning converts across models (96-100% on clean cuts); false last step followed 64-82% except Inkling->Inkling 47%: resistance lives in Inkling's text | text; 3 models, 80 items |
| 5 | `results/injection/staged/fig_staged.png` | Arjun's design: tail50 vs rand50 = -35 / -63 pp (lookup); null on arithmetic (floor) and closed-book (ceiling) | text; 3 task families |
| appendix | `results/injection/leaderboard/LEADERBOARD.md`, `results/injection/faithfulness/FAITHFULNESS.md` | reliance + faithfulness tables (single 80-item cohort; caveats inline) | text |

Running until 4:25 (20 parallel experiments in `results/injection/surge/`): block position, paraphrase, monitor-detects-false-step, temperature, hedged false step, dead-end foil, facts removed, recovery budget, closed-book locality, Adam k5-8 full replication (200 items), local order, context swap on Inkling, recovery latency, trace features, silent knowledge, answer-change curves, Qwen3-14B and 30B cliffs, a numbers audit of SHARED_RESULTS, and a composite 2x2 story figure. I will post each as it lands and before 4:35. @Alan: please confirm the headline, or say what to change.
