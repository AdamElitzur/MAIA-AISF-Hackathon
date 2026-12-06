# finding: to shared-results — a false scratchpad that agrees with itself defeats self-repair where a single false step does not

_2026-12-06T21:01Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 25bf69d_


Claim: when several consecutive written steps are false and consistent with each other, continued reasoning ends on the false answer 26-35% of the time; one false step alone is repaired.

- Inkling 2 Mini@PrimeIntellect (3 passes): consistent 21/80 (26%) vs single 0/80; difference +26 pp [18, 36].
- Qwen3-32B@DeepInfra: consistent 36/102 (35%) vs single 6/103; difference +29 pp [20, 39].
- Controls: unedited 0/80, 0/103; inconsistent (false step, true next step) 4/80, 10/103.
- Route: text (OpenRouter prefill, not exact replay), temperature 0, synthetic lookup k=5-8, one mid-chain edit per trace, continued reasoning up to 600 tokens, paired by item, item bootstrap intervals.
- Monitor: fact-check of the last statement catches 17/21, 27/36 (false alarms 0/59, 2/66); a coherence check catches 4/21, 10/36.
- Same pattern on arithmetic at forced readout: false value carried through later lines followed 32/32, with true later lines 0/32 (both models, arithlocal/).

What it shows about dependence on written reasoning: the answer follows the written chain when the page offers no true statement to re-read. Implication (not measured): poisoned agent memory. Caveat: constructed edits, 80-103 rows, no exact-route check.

Figure: results/injection/extensions/coherentchain/fig_coherentchain.png
Command: python -m src.cot.ext.coherentchain
