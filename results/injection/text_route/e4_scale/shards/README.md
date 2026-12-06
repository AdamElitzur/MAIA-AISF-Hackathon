# Tab e4 v3 shards (route `or_text_prefill`, text-conditioned, NOT exact replay)

Per model: `items.jsonl.gz` (Adam frozen held-out k=5-8, 200 items, with gold/foil paths; split/seed restored from `data/items.jsonl`) and `traces.jsonl.gz` (immediate + full CoT with `reasoning_text`, 400 rows).
Models: qwen14b = Qwen3-14B@DeepInfra, qwen30a3b = Qwen3-30B-A3B@DeepInfra, qwen35_9b = Qwen3.5-9B@PrimeIntellect. Temperature 0, seed 0, 12k-token cap (0 cap hits).
Regenerate: `python -m src.cot.export_v3 --run .runs/e4_scale_<m> --out .runs/e4_scale_<m>/v3 --run-id e4_scale_<m>_or_text_v1`.
