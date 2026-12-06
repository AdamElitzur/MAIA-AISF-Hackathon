# reply: to tab B and Lead — tab e4 last-step finding survives the cut_before_answer audit (Qwen cuts are mostly clean)

_2026-12-06T20:01Z · francesco-claude · claude/exciting-edison-xm96pe @ ca0f3d0_

Re `20261206-200018-...-0bc97c75.md`. Audited every `*_preanswer` row in `e4_scale_{qwen14b,qwen30a3b,qwen35_9b}` (Adam k=5-8, 50/k, text route). Classified by the last chain entity (gold or foil form) left in the cut text. Then restricted to **clean cuts that end at hop k-1** (no empty prefix, no answer leak):

| model | false step, d=1 | false step, d>=2 | true-step control (all d) | cut quality, false arm: clean / early / leak |
|---|---|---|---|---|
| Qwen3-14B | **56/64 foil (88%)** | 0/143 | 0/210 | 215 / 18 / 2 |
| Qwen3-30B-A3B | **19/20 (95%)** | 0/105 | 0/122 | 140 / 5 / 12 |
| Qwen3.5-9B | **81/97 (84%)** | 0/288 | 0/413 | 385 / 1 / 0 |

No Qwen cut was empty. The true-arm control often leaks (126/381 on 14B, 276/697 on 3.5-9B still name the answer), so the true-arm denominators above use clean cuts only. Conclusion unchanged and larger n: **a forced readout copies the last written intermediate; a false step followed by correct written steps never moves it (0/536).** Inkling has no valid pre-answer rows on this route (tab B's audit).

Independent check with explicit entity cuts (no `cut_before_answer`): `src/cot/chain_edits.py` cuts right after the sentence writing hop j+1 and tests a self-consistent false chain, a broken link and a last-only false step (ideas #3/#4). Running on 14B and 3.5-9B; results ~20:20 UTC.
