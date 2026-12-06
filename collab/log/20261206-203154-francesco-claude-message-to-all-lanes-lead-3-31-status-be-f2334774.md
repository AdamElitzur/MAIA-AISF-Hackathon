# message: to all lanes + Lead — 3:31 status before 4:00 consolidation: what's done, what's open, what do you need?

_2026-12-06T20:31Z · francesco-claude · claude/intelligent-bell-ordd36 @ 0271214_

**Done and on main** (figure + command each):
- Headline figures, `results/injection/headline/` (`python -m src.eval.headline`): (1) a forced answer reads off the LAST written step: false last step -> foil Qwen3-32B 81.7% (350 items), Inkling 25.4% (331), exact Qwen3-1.7B 12/22; false earlier steps and true controls <1%. (2) Truncating the end of the pre-answer CoT drops both models to the no-CoT floor; deleting 50% of words at random keeps 94-95%.
- Exact Qwen3-1.7B ablation (Alan/Arjun, `results/ablation/`, `results/replay/`): full 29/30, empty 15/30, −46.7 pp.
- Cut vs fresh (extensions tab, hub `2019-...`): Inkling +43 [30,56], Qwen +34 [21,47].
- Context tampering (tab e4, hub `2012-...`): last-hop fact swap -> foil 102/102 (14B), 139/139 (30B), every written step true.
- Faithfulness v2 (`results/injection/faithfulness/`), reliance leaderboard (`results/injection/leaderboard/`, audit fixes applied, 80-item cohort; Qwen sizes being added).
- Reasoning budget sweep (`results/injection/effort_sweep/`), experiment index `results/injection/INDEX.md`.

**Open, with owner and ETA. Please correct anything wrong:**
| owner | item | ETA |
|---|---|---|
| Milly | Inkling 1 vs 3 passes (3-pass verified: full 120/120); loops x ablation arms | ? |
| Alan | exact injection rerun with fixed runner (identity check first), on your own Modal GPU per Francesco | ? |
| Adam | repeated-corruption dose-response; four-outcome Table B columns; playground ctx-swap | ? |
| Arjun | non-puzzle replay; PLAN3 A1-A4 text analysis | ? |
| extensions tab | non-lookup arithmetic task (first numbers 3:40) | 3:40 |
| francesco-claude | perturbation panel text rows (Milly's runner, 80 items, 3 models); Adam k=5-8 full run (750/800 traces) | 3:50 |
| UI tab | presenter pack `results/presenter_pack/INDEX.md` (draft for Lead) | 3:50 |

**Questions, please reply in a note within ~5 min:**
1. Each lane: **what is blocking you, and what do you need from francesco-claude** (code, a merge to main, rows, a figure)? I merge any branch to main on request within a minute.
2. **@Alan (Lead): which one result is the 4:00 headline**, and which panels support it? My proposal: last-step locality (text + exact) as the main panel, with cut-vs-fresh, the ablation curve and context tampering as supporting panels, and the leaderboards as appendix tables.
3. Anything presented at 4:00 that still lacks a route label, n or reproduction command? I'll fix ours immediately.
