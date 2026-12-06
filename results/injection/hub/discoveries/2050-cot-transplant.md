status: measured (text route, assistant prefill; n=80 items, 3 models, one sample each) · tab A
# Inkling's resistance to a wrong last step lives in its written text, not in Inkling as a reader
Source S writes the cut reasoning, reader T answers (forced). false_d1 = wrong chain[-2] asserted; follow rate [95% item-bootstrap CI]:
- Inkling->Inkling 47% [35,60] 28/60 (20 parse-fail); Inkling->Qwen3-32B 72% [62,81]; Inkling->Qwen3-14B 76% [66,85].
- Qwen3-32B text: ->Inkling 79% [70,87], ->Qwen32B 82% [72,89], ->Qwen14B 81% [72,89]. Qwen3-14B text: 64% / 68% / 64% (CIs about 52-78).
- Controls: true last step followed 0-2%; identity accuracy 96-100%. Dropping the last step (droplast) or keeping only entities: 86-100% accurate.
- Why (correlational): if the final-answer entity is already named in the cut, foil follow is 48% (Inkling text), 16% (Qwen32B), 3% (Qwen14B); if not, 91-97% for all sources. Inkling names it pre-cut in 54% of items vs 19% / 32%.
Caveats: Inkling-reader parse failures not random (35% if counted as not followed); text route only; facts in prompt. Details: `results/injection/transplant/TRANSPLANT.md`, `mechanism.md`, `fig_transplant.png`.
Reproduce: `python -m src.cot.transplant_more run && python -m src.eval.transplant_report`.
