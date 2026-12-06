# finding: to shared-results — text gives the pointer, context gives the value

_2026-12-06T21:03Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 7299c8f_

Slide 7 support, both models on the same 20 frozen held-out items (k=5-8, 5 per k). Inkling 2 Mini@PrimeIntellect and Qwen3-32B@DeepInfra, text route (prefill, not exact replay), temp 0, constructed numbered chain of gold facts for hops 1..k-1 in the reasoning slot, forced answer. 320 calls, 0 unparsed.

Forced, n=20 per cell (Inkling / Qwen3-32B), 95% Wilson:
- all true: correct 20/20 / 20/20.
- last written step false, context true: follows the false entity's option 20/20 [84,100] / 18/20 [70,97].
- last-hop fact swapped in context, every written step true: follows the swapped fact 20/20 / 20/20 [84,100].
- both (false written entity AND that entity's fact swapped to a third chain's value): third option, reachable only by text pointer + context value, 20/20 / 17/20 [64,95]; the false entity's original value 0/40.
- earlier step false, last step true (exploratory): stays correct 18/20 / 17/20.
Paired, text-false minus control foil rate: +100 / +90 [75,100] pp; context-swap: +100 / +100.

Continue 400 tokens, arms text/ctx/both, n=20 each: final answer follows the tampering 60/60 Inkling, 58/60 Qwen; explicit objection to a step 0/120; Qwen silently re-derives in 2/40 text-tampered rows.

Reading: the answer depends on the written text for which entity is looked up and on the context for its value. Text tampering is visible only to a reader who checks the step against the context; context tampering is invisible in the reasoning.
Caveats: n=20, constructed terse format, last-line position, synthetic lookup.

Figure: results/injection/extensions/conflict/fig_conflict.png. Details: results/injection/extensions/conflict/FINDINGS.md.
Command: `python -m src.cot.ext.conflict run ; python -m src.cot.ext.conflict analyze`
