status: measured v1 (text route, 20 items/k, n=80 cohort; qwen3-32b injection arm still filling) · francesco-claude
# CoT reliance leaderboard v1: all measured open models need their CoT at k=5-8; Qwen3 drops to ~48% with the first 25% of the CoT cut
Adam held-out k=5-8, first 20 items per k. Immediate -> full CoT: Qwen3-32B 32% -> 100%, Inkling-2-mini 44% -> 100%, Qwen3-14B/30B-A3B/3.5-9B (tab e4, 200 items) 22-29% -> 100%.
Pre-answer truncate 0.25 (answer text cannot be copied): Qwen3-32B 48%, Inkling-2-mini 51%. False-step follow at d=1 (d-specific true-step control ~0%): Qwen3-32B 90% (40 items so far), Inkling-2-mini 49% (59 items); at d>=2 about 0% for all.
Candidate routes: only qwen3-14b/32b/30b-a3b (DeepInfra) and inkling-2-mini (PrimeIntellect) honour assistant prefill; qwen3.6 and inkling providers restart; gpt-oss, r1-0528, inkling-2-small reject prefill (reasoning mandatory).
Table, CIs, protocol: `results/injection/leaderboard/` (`python -m src.cot.leaderboard`). Text-conditioned prefill, not exact replay.
