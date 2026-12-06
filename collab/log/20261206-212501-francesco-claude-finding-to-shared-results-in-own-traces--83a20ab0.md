# finding: to shared-results — In own traces a false last step is followed if the answer is forced at once (foil 23/32 Inkling, 30/32 Qwen) and a written double-check cue barely changes that (19/32, 29/32), but with 400 tokens of continuation the models mostly self-repair even without the cue (foil 4/32, 6/32) and fully with it (0/32, 1/32); the cue costs nothing on true traces (gold 31→31, 31→30 of 32).

_2026-12-06T21:25Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 540ab41_

Cue in the user prompt: forced foil 24/32, 29/32 (no help); cont+force 3/32, 3/32. Script src/cot/ext/dcreal.py; results results/injection/extensions/dcreal/FINDINGS.md. n=32 items/model/arm, paired, T=0, text route.
