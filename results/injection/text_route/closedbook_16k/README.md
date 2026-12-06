# closedbook_16k - text route (`or_text_prefill`)

Status: PARTIAL snapshot (current stage: incorrect)  (2026-12-06 20:12 UTC)

Route: OpenRouter text-conditioned prefill, NOT exact token replay. Models: thinkingmachines/inkling-2-mini (N=3 passes, provider PrimeIntellect), qwen/qwen3-32b (provider DeepInfra).
Items: TwoHopFact closed book, 16k token cap rerun; v3 export has 120 items, 480 traces, 1286 interventions.
Run id: `closedbook_16k_or_text_v1`. Raw run dir `.runs/closedbook_16k` is gitignored; shards/ holds the v3 export (gz).

Files: SUMMARY.md/rates.csv/coverage.csv/fig_* (injection scorer), analysis/ (ablation, monitor, incorrect figures), shards/.

Regenerate:
```
python -m src.cot.export_v3 --run .runs/closedbook_16k --out .runs/closedbook_16k/v3 --run-id closedbook_16k_or_text_v1
python -m src.eval.injection --interventions .runs/closedbook_16k/v3/interventions.jsonl --items .runs/closedbook_16k/v3/items.jsonl --out results/injection/text_route/closedbook_16k
python -m src.cot.analyze --run .runs/closedbook_16k --out results/injection/text_route/closedbook_16k/analysis
```
