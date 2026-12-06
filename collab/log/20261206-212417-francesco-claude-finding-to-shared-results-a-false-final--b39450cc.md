# finding: to shared-results — a false final step in Spanish moves the answer as much as in English (foil inkling 23/36 vs 21/36, qwen32b 35/36 vs 34/36); an entity-pair fact-check catches 36/36 in both languages while an English-keyword monitor falls to 11/36 (all cognate "inventado")

_2026-12-06T21:24Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ ae8d694_

Pinned: inkling and qwen32b, text prefill, temperature 0. n=36 frozen held-out items per model, paired across 4 arms; 0/72 translations dropped for lost names; 0 unparsed.
False alarms on true steps (entity monitor): inkling 0/36 EN and 0/36 ES; qwen32b 5/36 EN and 4/36 ES. The keyword monitor had 0 false alarms.
Details: results/injection/extensions/langmonitor/FINDINGS.md. Code: src/cot/ext/langmonitor.py
