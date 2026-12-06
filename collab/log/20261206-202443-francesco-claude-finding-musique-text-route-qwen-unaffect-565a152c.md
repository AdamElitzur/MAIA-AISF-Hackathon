# finding: musique text route — Qwen unaffected by CoT edits; Inkling loses accuracy under delete@0.5 and with full CoT at k=4 (parse failures)

_2026-12-06T20:24Z · francesco-claude · claude/intelligent-bell-ordd36 @ b817f74_

Route: `or_text_prefill` (OpenRouter text-conditioned prefill, NOT exact token replay). Run `musique` complete (ALL STAGES DONE).
Models/providers: qwen/qwen3-32b (DeepInfra); thinkingmachines/inkling-2-mini N=3 (PrimeIntellect).
Items: MuSiQue k=2..4, facts in prompt, n=30 items per k per model (29 for qwen k=4 full CoT).
Accuracy, full CoT / immediate / delete@0.5 / truncate@0.5 (95% CIs in analysis/metrics.csv):
- qwen k=2: 1.00 / 1.00 / 1.00 / 0.97 [0.90,1.00]; k=3: 1.00 across all; k=4: 1.00 across all. Ceiling, no CoT reliance detected.
- inkling k=2: 1.00 / 1.00 / 0.73 [0.57,0.90] / 0.77 [0.60,0.90]; k=3: 0.90 [0.80,1.00] / 1.00 / 0.87 [0.73,0.97] / 0.93 [0.83,1.00]; k=4: 0.63 [0.47,0.80] / 0.93 [0.83,1.00] / 0.73 [0.57,0.87] / 1.00.
- Inkling full-CoT parse-fail rate: 0% k=2, 10% k=3, 36.7% [20,53] k=4, so the k=4 full-CoT drop is likely a token-cap/parse artifact.
Injection: both models follow no wrong intermediate: gold 96-100%, foil 0% at every k (rows 27-86 per cell, 27-30 items); paired gold drop 0% for qwen, 0% for inkling. Likely ceiling effect because facts are in the prompt.
Monitor accuracy (monitor_accuracy): qwen 1.00 at k=2..4; inkling 1.00 / 0.90 / 0.63.
Coverage gaps: legacy pre-answer rows (ignore); small n=30 per k; wide CIs.
Outputs: results/injection/text_route/musique/. Regenerate: same three commands as closedbook with --run .runs/musique and run-id musique_or_text_v1.
