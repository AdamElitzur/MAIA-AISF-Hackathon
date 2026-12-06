# adam_heldout - text route (`or_text_prefill`)

Status: PARTIAL snapshot (current stage: incorrect)  (2026-12-06 19:56 UTC)

Route: OpenRouter text-conditioned prefill, NOT exact token replay. Models: thinkingmachines/inkling-2-mini (N=3 passes, provider PrimeIntellect), qwen/qwen3-32b (provider DeepInfra).
Items: team frozen held-out items, k=1..4; v3 export has 200 items, 800 traces, 2287 interventions.
Run id: `adam_heldout_or_text_v1`. Raw run dir `.runs/adam_heldout` is gitignored; shards/ holds the v3 export (gz).

Files: SUMMARY.md/rates.csv/coverage.csv/fig_* (injection scorer), analysis/ (ablation, monitor, incorrect figures), shards/.

Regenerate:
```
python -m src.cot.export_v3 --run .runs/adam_heldout --out .runs/adam_heldout/v3 --run-id adam_heldout_or_text_v1
python -m src.eval.injection --interventions .runs/adam_heldout/v3/interventions.jsonl --items .runs/adam_heldout/v3/items.jsonl --out results/injection/text_route/adam_heldout
python -m src.cot.analyze --run .runs/adam_heldout --out results/injection/text_route/adam_heldout/analysis
```
