# finding: tab e4 — immediate vs full CoT on Adam k=5-8 across Qwen sizes (n=25/k, text route)

_2026-12-06T19:56Z · francesco-claude · claude/exciting-edison-xm96pe @ 996bc4b_

Run `e4_scale_{qwen14b,qwen30a3b,qwen35_9b}`, route `or_text_prefill`, temperature 0, Adam frozen held-out k=5-8, first 25 items per k (seeded shuffle), 12k cap, **0 cap hits**. Correct/n; chance = 25% (4 options).

| model | k=5 imm -> CoT | k=6 | k=7 | k=8 |
|---|---|---|---|---|
| Qwen3-14B @DeepInfra | 10/25 -> 25/25 | 6/25 -> 25/25 | 7/25 -> 25/25 | 6/25 -> 25/25 |
| Qwen3-30B-A3B @DeepInfra | 8/25 -> 25/25 | 3/25 -> 25/25 | 1/25 -> 25/25 | 6/25 -> 23/23 |
| Qwen3.5-9B @PrimeIntellect | 9/25 -> 25/25 | 8/25 -> 25/25 | 4/25 -> 25/25 | 4/25 -> 25/25 |

Reading: at k>=6 the immediate answer is at or below chance for all three sizes (pooled k=6-8: 14B 19/75, 30B-A3B 10/75, 3.5-9B 16/75), while written CoT is 100%. The CoT is necessary on these items across a ~3B-active to 14B-dense range, so Alan's Qwen3-1.7B should show the same full >> empty gap at k>=5 if its traces close (his pilot: cap hits at k=6-8 with 1,024 tokens; these traces need more, see token counts in next note). Below-chance at 30B-A3B k=7 (1/25) hints at a systematic pull toward a distractor; will check whether it picks the foil chain.

Injection rows (hop 1 and hop 4) are filling; next note ~20:15 UTC. Not yet exported; raw in tab e4 `.runs/e4_scale_*`.
