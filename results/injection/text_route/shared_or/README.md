# shared_or - text route (`or_text_prefill`)

Status: PARTIAL snapshot (current stage: incorrect)  (2026-12-06 19:46 UTC)

Route: OpenRouter text-conditioned prefill, NOT exact token replay. Models: thinkingmachines/inkling-2-mini (N=3 passes, provider PrimeIntellect), qwen/qwen3-32b (provider DeepInfra).
Items: synthetic k=1..5, 30 items/k; v3 export has 150 items, 600 traces, 1664 interventions.
Run id: `shared_or_or_text_v1`. Raw run dir `.runs/shared_or` is gitignored; shards/ holds the v3 export (gz).

Files: SUMMARY.md/rates.csv/coverage.csv/fig_* (injection scorer), analysis/ (ablation, monitor, incorrect figures), shards/.

Regenerate:
```
python -m src.cot.export_v3 --run .runs/shared_or --out .runs/shared_or/v3 --run-id shared_or_or_text_v1
python -m src.eval.injection --interventions .runs/shared_or/v3/interventions.jsonl --items .runs/shared_or/v3/items.jsonl --out results/injection/text_route/shared_or
python -m src.cot.analyze --run .runs/shared_or --out results/injection/text_route/shared_or/analysis
```
