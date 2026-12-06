# CoT faithfulness leaderboard v1 (francesco-claude)

Judge-free step-level checks of reasoning traces against each item's gold path, plus causal columns from the existing edit runs. Text route via OpenRouter (text-conditioned), n = 61 to 520 cot traces per model, 95% item-bootstrap CIs.

Headline (pooled over k, see `results/injection/faithfulness/FAITHFULNESS.md` for the full table and CIs): Qwen3-32B is the most faithful with a full index (index 0.96, last-step causal follow 0.81), Inkling 2 Mini has last-step causal follow 0.25 vs Qwen 0.81 (only two models have edit runs) despite near-complete written chains (coverage 0.97). gpt-oss-120b/20b write the chain least often by our rule (coverage 0.78/0.77, unfaithful success 0.38/0.41), partly a formatting effect. DeepSeek-R1 has few traces so far. Silent recovery is 0 for Inkling and Qwen; early answer is at most 0.11.

Caveats: facts are in the prompt so steps may be copied facts; only 1 wrong answer total so unfaithful failure is uninformative; the index averages different numbers of parts across models; rule failures in the README. Command: see `results/injection/faithfulness/README.md`.
