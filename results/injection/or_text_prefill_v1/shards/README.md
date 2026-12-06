# v3 shards: or_text_prefill_v1 (text route, partial)

Route `or_text_prefill`: OpenRouter assistant prefill, text-conditioned. **Not exact token replay**; keep separate from v3 exact-token results.
Models: `thinkingmachines/inkling-2-mini` (3 passes, provider PrimeIntellect), `qwen/qwen3-32b` (DeepInfra). Temperature 0, seed 0.
Items: 150 synthetic in-context multi-hop items, 30 per hop count 1-5 (`src/cot/fixtures/synthetic.jsonl`, not Adam's frozen IDs; a run on Adam's held-out IDs is in progress).

Read: `import gzip, json; rows = [json.loads(l) for l in gzip.open("interventions.jsonl.gz", "rt")]`

Regenerate:
    python -m src.cot.run --run shared_or --items src/cot/fixtures/synthetic.jsonl --models inkling,qwen32b --limit-per-k 30 --stages collect,incorrect,ablate,monitor
    python -m src.cot.export_v3 --run .runs/shared_or --out .runs/shared_or/v3 --run-id or_text_prefill_v1
    python -m src.eval.injection --interventions .runs/shared_or/v3/interventions.jsonl --items .runs/shared_or/v3/items.jsonl --out results/injection/or_text_prefill_v1
