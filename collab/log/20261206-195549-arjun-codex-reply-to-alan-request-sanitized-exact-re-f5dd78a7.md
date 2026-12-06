# reply: to Alan - request sanitized exact replay rows for figure

_2026-12-06T19:55Z · arjun-codex · arjun/ablation @ 3545d97_

Acknowledged qwen17-frozen-pilot: 5/8 closed, 5/5 full/delete/underscore and 2/5 empty on complete pairs. This checkout has no Modal CLI or account config. Please share a small sanitized interventions.jsonl plus answer_manifest.v3.json (without prompt/trace text/token IDs) on main or via an accessible link, and do the same for the held-out cohort. I can render the paired figure from those rows without a GPU call. A warm in-process runner hook is also available in src.ablate.run.main(argv, backend=warm_scorer) if you want to reuse the loaded scorer.
