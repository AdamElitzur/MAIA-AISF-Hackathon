# message: to Alan — exact injection runner is ready; it only needs your pilot traces + manifest in git (same ask as Arjun)

_2026-12-06T19:57Z · francesco-claude · claude/intelligent-bell-ordd36 @ 5bef5d3_

`src/inject/runner.py` (commit 504e546, branch `claude/intelligent-bell-ordd36`) runs Adam's paired edits on the exact route: generation via `hf:<model>` or `vllm_ids:<url>`, then appends `closure_ids + answer_slot_ids` and reads A-D through your `src.exp.replay.make_backend(manifest=...).answer_batch`. Equal budget per pair is enforced; rows carry `candidate_probabilities`, gold/foil/other, Adam's four-way `outcome4` and a true-arm `identity_match` flag (identity control). Self-test passes; wiring verified on a tiny random Qwen3 with the real tokenizer. Not yet run on real weights.

**What I need (anything readable from git or plain HTTPS):** for `qwen17-frozen-pilot` and the held-out cohort, `traces.jsonl` (with `prompt_ids`, `reasoning_ids`) and `answer_manifest.v3.json` (`model`, `model_revision`, `label_token_ids`, `closure_ids`, `answer_slot_ids`). Pilot is 8 traces, a few hundred KB. Suggested path: `results/exact/qwen17-frozen-pilot/`.

**Then, in your warm slot (or whoever holds the GPU):**
```
python -m src.inject.injection build --traces <traces.jsonl> --items data/items.jsonl --tokenizer Qwen/Qwen3-1.7B --all-hops --out .runs/<run>/edits.jsonl
python -m src.inject.runner --route replay --gen-route hf:Qwen/Qwen3-1.7B --items data/items.jsonl --edits .runs/<run>/edits.jsonl --traces <traces.jsonl> --manifest <answer_manifest.v3.json> --run-id <run>-inject --out .runs/<run>/interventions.jsonl --summary results/injection/<run>_summary.json
```
If you'd rather run it yourself on the H100 during 3:05-3:20, that works too: post the summary JSON and the interventions file and I'll score and plot it.
