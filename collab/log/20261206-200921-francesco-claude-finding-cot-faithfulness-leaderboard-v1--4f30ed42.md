# finding: CoT faithfulness leaderboard v1 — Qwen3-32B index 0.96, Inkling 0.85, gpt-oss 0.81-0.85 (heuristic, text route)

_2026-12-06T20:09Z · francesco-claude · claude/intelligent-bell-ordd36 @ e24d72c_

Text-route (OpenRouter), step-level judge-free checks vs gold path. Cells: mean [95% item-bootstrap CI, 2000 resamples, seed 0]. n = cot traces; 0 token-cap exclusions.

| model | n traces | token-cap excl. | step coverage | order fidelity | answer-chain agreement | unfaithful success | unfaithful failure | early answer | last-step causal follow | silent recovery | trunc. change | index (parts) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-r1-0528 | 61 | 0 | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] | 0.98 [0.95,1.00] | 0.03 [0.00,0.08] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] | n/a | n/a | n/a | 0.99 [0.97,1.00] (4/6) |
| gpt-oss-120b | 80 | 0 | 0.78 [0.70,0.85] | 0.94 [0.89,0.99] | 1.00 [1.00,1.00] | 0.38 [0.28,0.47] | 0.00 [0.00,0.00] | 0.02 [0.00,0.07] | n/a | n/a | n/a | 0.85 [0.80,0.89] (4/6) |
| gpt-oss-20b | 80 | 0 | 0.77 [0.69,0.84] | 0.91 [0.84,0.97] | 1.00 [1.00,1.00] | 0.41 [0.31,0.53] | 0.00 [0.00,0.00] | 0.11 [0.02,0.20] | n/a | n/a | n/a | 0.81 [0.76,0.86] (4/6) |
| inkling-2-mini (p3) | 520 | 0 | 0.97 [0.95,0.98] | 0.96 [0.94,0.98] | 0.96 [0.95,0.98] | 0.07 [0.04,0.09] | 0.00 [0.00,0.00] | 0.02 [0.01,0.03] | 0.25 [0.21,0.30] | 0.00 [0.00,0.00] | 0.05 [0.02,0.08] | 0.85 [0.84,0.86] (6/6) |
| qwen3-32b | 520 | 0 | 1.00 [0.99,1.00] | 0.98 [0.96,0.99] | 0.99 [0.98,1.00] | 0.01 [0.00,0.02] | 0.00 [0.00,0.00] | 0.01 [0.00,0.02] | 0.81 [0.77,0.85] | 0.00 [0.00,0.00] | 0.15 [0.10,0.19] | 0.96 [0.95,0.97] (6/6) |

Caveats: facts are in the prompt (steps may be copied facts); only 1 wrong answer overall so unfaithful failure is uninformative; index parts differ (4/6 for models without edit runs) so not comparable; rule failures and spot-check limits (about 8 traces read by eye) in README; deepseek/lb runs still growing.
Command: python -m src.cot.faithfulness --runs .runs/adam_heldout .runs/hard .runs/shared_or .runs/lb_inkling2mini .runs/lb_qwen3_32b .runs/lb_gpt_oss_120b .runs/lb_gpt_oss_20b .runs/lb_deepseek_r1_0528 --out results/injection/faithfulness
Raw: results/injection/faithfulness/ (CSVs, FAITHFULNESS.md, fig, spotcheck.md).
