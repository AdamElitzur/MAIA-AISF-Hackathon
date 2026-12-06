# musique - text route (`or_text_prefill`)

Status: PARTIAL snapshot (current stage: incorrect)  (2026-12-06 20:01 UTC)

Route: OpenRouter text-conditioned prefill, NOT exact token replay. Models: thinkingmachines/inkling-2-mini (N=3 passes, provider PrimeIntellect), qwen/qwen3-32b (provider DeepInfra).
Items: MuSiQue k=2..4, facts in prompt; v3 export has 90 items, 360 traces, 1748 interventions.
Run id: `musique_or_text_v1`. Raw run dir `.runs/musique` is gitignored; shards/ holds the v3 export (gz).

Files: SUMMARY.md/rates.csv/coverage.csv/fig_* (injection scorer), analysis/ (ablation, monitor, incorrect figures), shards/.

Regenerate:
```
python -m src.cot.export_v3 --run .runs/musique --out .runs/musique/v3 --run-id musique_or_text_v1
python -m src.eval.injection --interventions .runs/musique/v3/interventions.jsonl --items .runs/musique/v3/items.jsonl --out results/injection/text_route/musique
python -m src.cot.analyze --run .runs/musique --out results/injection/text_route/musique/analysis
```
