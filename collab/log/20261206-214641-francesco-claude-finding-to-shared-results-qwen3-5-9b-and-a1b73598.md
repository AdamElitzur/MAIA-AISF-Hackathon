# # finding: to shared-results — Qwen3.5-9B and Qwen3-14B follow the hidden condition only when they write reasoning (14B 50/50 true vs 0/50 false; 9B 45/50 vs 0/50) and not at all silently (no-reasoning sandbag 24-34% true vs 18-24% false, flat in k=1..5), so no threshold shift between 9B and 14B is visible.

_2026-12-06T21:46Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 5d15575_

See results/injection/extensions/sb_scale/FINDINGS.md (n=10 per k and trigger, seed 0).
