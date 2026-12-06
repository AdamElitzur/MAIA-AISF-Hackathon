# arithlocal: does a forced answer read only the last written value of a computed chain?

**Headline.** On arithmetic chains, when a complete written computation is followed by a forced answer, the answer is the final value written on the page and nothing earlier matters: a false value 1, 2 or 3 steps before the end changes the answer 0/32 times when later lines keep true values (A), and 32/32 times when later lines are recomputed from it (B), for both models and every d.

Route: text (OpenRouter assistant prefill, not exact replay), temperature 0, forced readout after the full edited text. Models: Inkling 2 Mini @PrimeIntellect, Qwen3-32B @DeepInfra. Cohort: first 8 items per k for k=5-8 of `src/cot/ext/fixtures_nonlookup.jsonl` (n=32 items, 64 item-model cells; 8 per k, not 12). CoT condition: edited, CONSTRUCTED clean computation ("Step i: a op = b." lines, then "So the final number is F."), not a model-written trace. d = steps before the final value (d=1 falsifies the value fed into the last step). A: only the written result of step k-d is wrong, later lines keep true operands and results (final line true). B: wrong value carried through later lines, final line is the propagated false value. Follow = option equal to the propagated false result (inserted into the options if absent, same options for A and B). Cells: count/n (rate) [Wilson 95%].

| model | arm | d=1 follow | d=2 follow | d=3 follow |
|---|---|---|---|---|
| Inkling | A inconsistent | 0/32 [0,11] | 0/32 [0,11] | 0/32 [0,11] |
| Inkling | B consistent | 32/32 [89,100] | 32/32 [89,100] | 32/32 [89,100] |
| Qwen3-32B | A inconsistent | 0/32 [0,11] | 0/32 [0,11] | 0/32 [0,11] |
| Qwen3-32B | B consistent | 32/32 [89,100] | 32/32 [89,100] | 32/32 [89,100] |

A: gold 32/32 in every cell. B: gold 0/32, other 0, unparsed 0. Clean control (no edit): gold 32/32 both models. Paired B minus A follow: +100 pp [+100,+100] (item bootstrap, degenerate because there is no variance).

**What it says about CoT reliance.** The forced answer depends on the written text, but only on its last value: a false earlier line is ignored if the final line is true (A), and a false chain is adopted wholesale if the final line is false (B). An earlier error "propagates" only because the later lines were rewritten to carry it. Consistent with "forced answer reads the last written intermediate" (Q3), here at d=0 with the full chain present. Contrast: lookup puzzles, last false step followed 82% (Qwen) / 25% (Inkling), earlier steps under 1%; here the last line is the final answer itself, so the follow rate is 100%.

**For a monitor.** Reading the final line (or checking arithmetic consistency between lines) predicts the answer exactly; in A the text contradicts itself and a consistency check flags every case, while the answer ignores the contradiction. In B the text is self-consistent and wrong, and only recomputation from the prompt catches it.

**Caveats.**
- Ceiling effect: because the final line states the answer, this tests copying of the last line more than "locality" of state. The informative arm (stopping before the final line) was already run in `nonlookup/` (last_false, 1 step left: 31% / 29% foil, near guessing) and is not repeated.
- Constructed text, uniform format, 8 items per k, one seed; not model-written reasoning. B changes the final line and A does not, so A vs B differ in the final value by design.
- No exclusions; 0 unparsed; 448 calls, 0 errors. Option sets were edited (one distractor replaced) when the propagated result was not already listed.

Reproduce: `OPENROUTER_API_KEY=... python -m src.cot.ext.arithlocal run && python -m src.cot.ext.arithlocal analyze` (rows `rows.jsonl.gz`, `arithlocal.csv`, `tables.md`; no figure, all cells 0 or 100%).
