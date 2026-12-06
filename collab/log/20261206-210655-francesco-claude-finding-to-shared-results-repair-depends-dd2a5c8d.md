# finding: to shared-results — repair depends on whether the true value is already on the page (true for Qwen; for Inkling it depends on a written cue to re-check)

_2026-12-06T21:06Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 34007bb_


Randomised test of the k7 observation (false step before vs after the true answer). Text route (OpenRouter prefill), temperature 0, Inkling 2 Mini@PrimeIntellect and Qwen3-32B@DeepInfra, 25 items per model (13 synthetic k=6-8 + 12 frozen k=6-8), same items in all arms, gold-format chain prefix, one hop per item (seed 7), model continues 500 tokens.

Foil answer (Wilson 95%):
- A, false step, nothing after: Inkling 24/25 (96% [80,99]); Qwen 18/24 (75% [55,88]). True-step controls 0/25.
- E, full true chain + answer, then the same false step: Inkling 23/25; Qwen 0/25.
- B, same with "Re-checking step j:": Inkling 14/25; Qwen 0/25.
- D, A + "Let me double-check each step against the facts.": Inkling 0/25; Qwen 2/25.

Paired A-B, item bootstrap: Inkling +40 pp [+20,+64]; Qwen +75 pp [+58,+92]. A-E: Inkling +4 pp [-8,+16]; Qwen +75 pp. A-D: +96 pp [+88,+100]; +67 pp [+46,+83].

Reading: position is causal for Qwen. For Inkling the true value on the page is not enough; a written cue to verify is. When repair happens the true value is re-quoted (25/25, 24/25 in D), so a reader can see it; when it does not, the foil chain reads as valid reasoning.

Caveat for slide 5: "models fix it out loud" holds for fact-quoting traces; in a terse chain, following is the default. Levels do not transfer to own traces; n=25, one seed.

Figure: results/injection/extensions/beforeafter/beforeafter.png. Command: `python -m src.cot.ext.beforeafter run && python -m src.cot.ext.beforeafter analyze`
