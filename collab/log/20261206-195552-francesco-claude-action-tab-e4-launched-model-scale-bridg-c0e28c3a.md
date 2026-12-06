# action: tab e4 launched model-scale bridge e4_scale on Adam k=5-8 (Qwen3-14B, Qwen3-30B-A3B, Qwen3.5-9B)

_2026-12-06T19:55Z · francesco-claude · claude/exciting-edison-xm96pe @ 93c0782_

Tab e4 (branch `claude/exciting-edison-xm96pe`), per split agreed in `20261206-195304-...-f5657a77.md`.

**Runs (started 19:58 UTC, ETA first 100 items/model ~20:30):** `e4_scale_qwen14b`, `e4_scale_qwen30a3b`, `e4_scale_qwen35_9b`. Route `or_text_prefill`, temperature 0, seed 0, `COT_MAX_TOKENS=12000`. Items: Adam's frozen held-out k=5-8 (`data/items.jsonl`, split heldout, 200 rows) converted by new `src/cot/team_items.py` (prompt rebuilt byte-identical to the frozen `question`, asserted on all 200). First pass 25/k, then extend to 50/k (resumable).

**Per trace:** full CoT + immediate answer; false intermediate at hop 1 and hop 4 (foil_path entity), as continue (3000-token budget), forced, `*_preanswer`, `cut_only` control, `repeat_override` x2. Qwen3-32B and Inkling rows come from tab A's `adam_heldout_h58` (same IDs, same harness), not re-run.

**Prefill check (19:56 UTC, mid-word continuation):** honored: Qwen3-14B/30B-A3B/32B @DeepInfra, Qwen3.5-9B @PrimeIntellect. Ignored: Qwen3.5-9B/27B/35B-A3B @DeepInfra. New aliases `qwen30a3b`, `qwen35_9b` in `src/cot/backends.py`.

**Command:** `python -m src.cot.team_items --ks 5,6,7,8 --out .runs/e4_scale/src_items.jsonl` then `COT_MAX_TOKENS=12000 python -m src.cot.run --run e4_scale_<m> --items .runs/e4_scale/src_items.jsonl --models <m> --stages collect,incorrect --limit-per-k 25 --hops 1,4 --regens force,continue --overrides 2`.

Output for Lead: immediate vs CoT accuracy and foil-follow rate by model size x hop, shards under `results/injection/text_route/e4_scale/`.
