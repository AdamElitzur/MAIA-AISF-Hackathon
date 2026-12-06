status: measured (extensions tab), route or_text_prefill (text-conditioned, NOT exact replay)
# A model that can answer the remaining hops outright fails to finish them from its own half-written trace (frozen items)
Cohort: Adam's frozen held-out items, k=5-8, first 20 per k by order (80 items); Inkling 2 Mini@PrimeIntellect (3 passes) and Qwen3-32B@DeepInfra, temperature 0. Cells with 3 hops left unwritten, derived cuts only (prefix names every chain entity 1..j and none after), paired. 160/160 full traces correct and uncapped.
Cut trace + forced answer vs fresh 3-hop sub-question from the same entity (immediate): Inkling 34/63 (54%) vs 61/63 (97%), +43 pts [30, 56]; Qwen3-32B 30/70 (43%) vs 54/70 (77%), +34 pts [21, 47]. Same sign at 2 and 4 hops left.
One reduction sentence alone ("So far: ... So the question reduces to: <sub-question>"): Inkling 55/63 (+33 [22, 46] over cut), Qwen 43/70 (+19 [6, 31]).
CI method: Wilson over rows for single cells; item-clustered bootstrap for paired differences.
Excluded: the arm that appends the reduction sentence after the cut trace (239/397 replies not a letter, readout failure). Dropped cut cells of 240 per model: Inkling 39 no clean cut + 14 fact-list cuts; Qwen 30 no clean cut.
Limit: same relation templates as the synthetic fixtures, so a new sample, not a new task.
Files: `results/injection/extensions/replicate/` (FINDINGS.md, by_condition.csv, rows.jsonl.gz, traces.jsonl.gz, fig_replicate.png).
Command: `python -m src.cot.ext.replicate run` (2,074 calls) then `python -m src.cot.ext.replicate analyze`.
