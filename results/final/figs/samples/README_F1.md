# Sample figures F1a–F1c (key idea: the answer is the last written entity, looked up in the current context)

Rebuild all three: `python3 -m src.eval.plot_sample_f1` (reads committed CSVs only; no model calls). Intervals are 95% Wilson on rows.

## F1a — 2×2 conflict test
- Path: `results/final/figs/samples/f1a_conflict_2x2.png` (`.pdf`)
- Caption: Inkling 2 Mini / Qwen3-32B, forced answer on the same 20 frozen k=5–8 items. False last entity: answer follows it 20/20 / 18/20. Swapped context fact: 20/20 / 20/20. Both: third option 20/20 / 17/20, with the old value 0/40. Earlier step false: stays correct 18/20 / 17/20.
- Source: `results/injection/extensions/conflict/conflict.csv` (`mode=force`; also on `origin/claude/charming-brahmagupta-z40xxc`)

## F1b — false step by position
- Path: `results/final/figs/samples/f1b_false_step_by_position.png` (`.pdf`)
- Caption: A false last step steers the forced answer (Inkling 25%, Qwen3-32B 82%, three more Qwen sizes 92–98%, exact Qwen3-1.7B 55%). A false earlier step does so ≤1% on the text route and 1/36 on exact Qwen3-1.7B. When the model keeps reasoning, it ends on the false answer 20/1,120 (Qwen3-32B) and 65/1,109 (Inkling).
- Sources: `results/injection/headline/headline.csv` (cohort `pooled3`, unfiltered; Qwen3-1.7B exact rows); `results/injection/text_route/e4_scale/preanswer_scored.csv` (clean cuts, parse failures excluded, which reproduces 86/90, 90/95, 81/83 and 2/748); `results/injection/extensions/figpack/numbers.csv` (F3 `inject_false`)
- Note: headline.csv gives rates only, so the counts are rate × n_rows, which round exactly to integers. On the leak-filtered k=5–8 cohort the last-step rates are 69% (Inkling) and 98% (Qwen3-32B), stated in the subtitle.

## F1c — cut vs fresh, 7 models
- Path: `results/final/figs/samples/f1c_cut_vs_fresh.png` (`.pdf`)
- Caption: A model's own chain cut with 3 hops left answers worse than the same 3 hops asked fresh in all 7 models. The gap is +27 to +55 pp: Phi-4 +55, Inkling +43, GLM-4.5-Air +38, Qwen3-32B +34, Qwen3-14B +28, Llama 3.3 70B +28, Qwen3.5-9B +27.
- Sources: `results/injection/extensions/figpack/numbers.csv` (F1 rows, 4 models); `results/injection/extensions/visible/visible.csv` (Llama 3.3 70B, Phi-4; hops_left=3); `results/injection/extensions/otherfam/by_condition.csv` (GLM-4.5-Air; remaining=3)
- Note: figpack `numbers.csv` F1 has only 4 models, so the other 3 come from their source CSVs. Gaps are unpaired differences of counts. They match the paired source values.
