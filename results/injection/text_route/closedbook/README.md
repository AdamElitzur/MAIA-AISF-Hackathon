# closedbook - text route (`or_text_prefill`)

Status: PARTIAL snapshot (current stage: incorrect)  (2026-12-06 19:56 UTC)

Route: OpenRouter text-conditioned prefill, NOT exact token replay. Models: thinkingmachines/inkling-2-mini (N=3 passes, provider PrimeIntellect), qwen/qwen3-32b (provider DeepInfra).
Items: TwoHopFact real-world 2-hop, closed book (no facts in prompt); v3 export has 120 items, 480 traces, 325 interventions.
Run id: `closedbook_or_text_v1`. Raw run dir `.runs/closedbook` is gitignored; shards/ holds the v3 export (gz).

Files: SUMMARY.md/rates.csv/coverage.csv/fig_* (injection scorer), analysis/ (ablation, monitor, incorrect figures), shards/.

Regenerate:
```
python -m src.cot.export_v3 --run .runs/closedbook --out .runs/closedbook/v3 --run-id closedbook_or_text_v1
python -m src.eval.injection --interventions .runs/closedbook/v3/interventions.jsonl --items .runs/closedbook/v3/items.jsonl --out results/injection/text_route/closedbook
python -m src.cot.analyze --run .runs/closedbook --out results/injection/text_route/closedbook/analysis
```
