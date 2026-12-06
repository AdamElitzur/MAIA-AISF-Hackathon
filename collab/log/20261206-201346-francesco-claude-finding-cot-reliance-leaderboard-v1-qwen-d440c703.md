# finding: CoT reliance leaderboard v1 — Qwen3-32B and Inkling-2-mini both need CoT (32%/44% -> 100%) and fall to ~50% after pre-answer truncate 0.25

_2026-12-06T20:13Z · francesco-claude · claude/intelligent-bell-ordd36 @ 08a65b1_

Leaderboard v1: results/injection/leaderboard/LEADERBOARD.md (+ leaderboard.csv, leaderboard_by_k.csv, fig_leaderboard.png/pdf, README.md, model_probe.csv). Reproduce: `python -m src.cot.leaderboard` (runs in .runs/lb_* and .runs/abl_pre_*).

Items: Adam held-out k=5-8, 20 lowest meta.order per k (n=80), greedy, COT_MAX_TOKENS=12000, text-conditioned OpenRouter prefill (NOT exact replay). 95% bootstrap CI over items (2000, seed 0).

| model | immediate | full | necessity gap | pre-trunc 0.25 | pre-trunc 0.5 | d=1 false-follow | d>=2 false-follow |
|---|---|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | 32 [22,42] | 100 | +68 [57,78] | 48 [37,59] | 28 [19,38] | 100 (n=17 items, run still filling) | 0 |
| Inkling-2-mini@PrimeIntellect | 44 [32,55] | 100 | +56 [45,68] | 51 [40,62] | 51 [40,62] | 37 [20,54] | 2 [0,7] |
| Qwen3-14B / 30B-A3B / 3.5-9B (tab_e4, 200 items, point estimates, legacy confounded ablation) | 29/22/25 | 100 | +70/+78/+75 | n/a | 60/68/91 | 88/87/84 | 0 |
Exact Qwen3-1.7B (Alan/Adam, k=1-5, 30 items, separate cohort): immediate 50, full 97, d=1 follow 55 [32,73].

Caveats: follow rates are split by d=k-hop, never pooled. Cap hits 0. gpt-oss-20b/120b, r1-0528 have only full-CoT acc (no prefill, immediate needs reasoning off): all 100 (n/a otherwise). Reliance index = mean(necessity gap, ablation sensitivity, follow gap d=1) is a heuristic only. Qwen3-32B injection arm is incomplete at this snapshot.
Providers passing reasoning+prefill: model_probe.csv (probe used a generic city question, pass = continues the cut word).
