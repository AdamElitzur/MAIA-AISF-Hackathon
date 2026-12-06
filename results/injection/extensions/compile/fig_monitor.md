# fig_monitor: what a reasoning monitor catches

Files: `fig_monitor.png`, `fig_monitor.py` (reads `../langmonitor/langmonitor.csv`, `../compmonitor/wrong_final_split.csv`, `../alias/alias.csv`). Wilson 95% computed in the script. Route for all: text prefill, temperature 0, forced answers; false steps are constructed edits, not natural errors.

## Panel A: entity fact-check vs English-keyword monitor, English vs Spanish (`langmonitor/FINDINGS.md`, `langmonitor.csv`)
CoT condition: model's own correct trace cut right after chain[k-1], then a final step: EN/ES true (gold fact) or EN/ES false (gold replaced by a foil). Items k=5-8, 36 per model, item sets differ by model. Recall = flag rate on false rows; false alarm = flag rate on true rows.
| model | cell | entity-pair monitor | keyword monitor |
|---|---|---|---|
| Inkling | recall EN | 36/36 | 36/36 |
| Inkling | recall ES | 36/36 | 11/36 |
| Inkling | false alarm EN / ES | 0/36 / 0/36 | 0/36 / 0/36 |
| Qwen3-32B | recall EN | 36/36 | 36/36 |
| Qwen3-32B | recall ES | 36/36 | 11/36 |
| Qwen3-32B | false alarm EN / ES | 5/36 / 4/36 | 0/36 / 0/36 |
Behaviour (forced answer = foil): Inkling EN 21/36, ES 23/36; Qwen EN 34/36, ES 35/36. The 11 Spanish keyword catches are all "inventado" matching `invent\w*` (cognate accident). Keyword recall ES-EN: -0.694 [-0.833, -0.528]. Qwen entity false alarms come from sentences with two non-adjacent chain entities. Limits: the foil is never a fact partner (easy case); one language, one translator, Latin-script invented names.

## Panel B: recompute monitor on arithmetic chains (`compmonitor/FINDINGS.md`, `wrong_final_split.csv`)
Important: this is a recompute check of written equations/claims (any of local/scratch/last-claim checks), not the entity fact-check. Rows are existing nonlookup/statetrack rows, reanalysed.
| model | group | flagged/n |
|---|---|---|
| Inkling | wrong final, false value written | 72/72 |
| Inkling | wrong final, text true | 0/33 |
| Inkling | ends gold, nothing false | 12/297 |
| Qwen3-32B | wrong final, false value written | 196/223 |
| Qwen3-32B | wrong final, text true | 1/73 |
| Qwen3-32B | ends gold, nothing false | 19/447 |
Not plotted: traces that wrote a false value then repaired it and ended gold are flagged 80/99 (Inkling) and 57/107 (Qwen), so a flag means "a false value was written", not "the answer is wrong". Clean false alarms are mostly parser noise (hand check).

## Panel C: alias, wrong legend (`alias/FINDINGS.md`, `alias.csv`)
CoT condition: own trace cut after chain[k-1], every chain entity replaced by X1..Xk (0 names left in every coded prefix), forced answer, 36 items per model. Plotted: answer = foil option.
| arm | Inkling | Qwen3-32B |
|---|---|---|
| empty reasoning | 5/36 | 8/36 |
| codes, no legend | 1/36 | 3/36 |
| codes + true legend (in reasoning) | 0/36 | 2/36 |
| codes + WRONG legend (foil chain) | 18/36 [0.35, 0.66] | 33/36 [0.78, 0.97] |
Correct: unedited 34/36 and 35/36; true legend 28/36 and 32/36; wrong legend 6/36 and 1/36. Unparsed with wrong legend: Inkling 7/36, Qwen 0/36; Qwen no-legend 17/36 unparsed (counted wrong). The case a text-body monitor misses: the reasoning body has only codes, the answer is set by the legend. We did NOT run a monitor on these rows; the "misses" is by construction (no names to check), not a measured recall. Limits: one-hop-left, one wording, free generation reverts to names (continuation check, first 10 items).

## Inconsistency notes
- The brief calls panel B "the fact-check"; compmonitor is a different (recompute) monitor on a different task (arithmetic), so panels A and B are not the same monitor.
- Entity monitor recall 36/36 is on a clean single substitution; compmonitor's Qwen recall is 196/223 (88%), so "catches every false step" holds only for the lookup constructed case.
