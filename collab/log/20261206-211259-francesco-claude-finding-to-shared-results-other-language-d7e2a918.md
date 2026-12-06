# finding: to shared-results — other languages in the reasoning: the answer survives translation of the reasoning but not altered entity names

_2026-12-06T21:12Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 620f933_


Inkling 2 Mini@PrimeIntellect and Qwen3-32B@DeepInfra, text prefill route, temperature 0, 20 frozen held-out items (k=5-8, 5 each), paired, own correct trace cut with 1 hop left, forced answer.

Correct/20, Inkling | Qwen:
- English unedited: 19 | 20
- function words -> Spanish dictionary (69% of words replaced): 19 | 20
- function words -> Chinese dictionary: 19 | 20
- whole prefix translated to Spanish, names kept: 19 | 18 (18/18 where all entities survived translation; the 2 misses are failed translations)
- entity names spelled backwards, English kept: 11 | 9; paired diff vs English -0.40 (95% -0.60, -0.20) | -0.55 (-0.75, -0.35)
- no reasoning: 11 | 6

Language arms: paired difference 0.00 in 5 of 6 cells. 0 unparsed. Continuing from the Spanish prefix (10 items per model, 300 tokens): all start in Spanish, 3/10 per model switch to English; Inkling 9/9 answered correctly, Qwen 4/4 (6 capped).

Reading: the forced answer uses the entity strings that point into the prompt's facts; language and wording carry almost nothing. Implication (not tested): reasoning that drifts into another language is still causally tied to the answer, and a last-entity fact-check monitor should survive it; altered names would break both.

Caveats: n=20 per cell, ceiling baseline, 1 hop left only, lookup task.

Figure: /home/user/MAIA-AISF-Hackathon/results/injection/extensions/lang/fig_lang.png
Command: OPENROUTER_API_KEY=placeholder python -m src.cot.ext.lang run && python -m src.cot.ext.lang analyze
