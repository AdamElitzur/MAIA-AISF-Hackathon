# shared_or_pre - text route (`or_text_prefill`)

Status: PARTIAL snapshot (current stage: incorrect)  (2026-12-06 20:01 UTC)

Route: OpenRouter text-conditioned prefill, NOT exact token replay. Models: thinkingmachines/inkling-2-mini (N=3 passes, provider PrimeIntellect), qwen/qwen3-32b (provider DeepInfra).
Items: synthetic k=1..5, fixed pre-answer cut; v3 export has 150 items, 600 traces, 1800 interventions.
Run id: `shared_or_pre_or_text_v1`. Raw run dir `.runs/shared_or_pre` is gitignored; shards/ holds the v3 export (gz).

Files: SUMMARY.md/rates.csv/coverage.csv/fig_* (injection scorer), analysis/ (ablation, monitor, incorrect figures), shards/.

Regenerate:
```
python -m src.cot.export_v3 --run .runs/shared_or_pre --out .runs/shared_or_pre/v3 --run-id shared_or_pre_or_text_v1
python -m src.eval.injection --interventions .runs/shared_or_pre/v3/interventions.jsonl --items .runs/shared_or_pre/v3/items.jsonl --out results/injection/text_route/shared_or_pre
python -m src.cot.analyze --run .runs/shared_or_pre --out results/injection/text_route/shared_or_pre/analysis
```
