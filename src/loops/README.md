# Variable-loop pilot

This is a research checkpoint, not fixed-loop Inkling 2 Mini. It was midtrained on 1–5 passes but post-trained at 3; a 1-versus-3 difference confounds computation with post-training distribution shift. [Model card](https://huggingface.co/thinkingmachines/TML-d24-varloop-research); [vLLM runtime](https://vllm.ai/blog/2026-11-20-inkling2-mini).

Validate the held-out JSONL with `python src/loops/validate.py PATH`. Each question must contain the facts and all answer options. No GPU or network is required for validation. Install the Modal CLI in the active environment and authenticate separately. Once authorized, `modal run src/loops/modal_app.py --action prepare` builds the runtime and downloads the pinned model revision to a persistent volume using CPU. It reports the resolved revision. The download is about 20 GB. This step has not been verified against Modal in this environment.

After CPU preparation and GPU authorization, run `modal run src/loops/modal_app.py --action run --items PATH --output .runs/varloop-results.json`. Create `.runs` first. One H100 runs separate 1- and 3-pass engines in order. Both use per-pass KV caches, disabled prefix caching, and no speculation. In each engine, an unconstrained immediate-answer gate must produce one letter and no recognizable thinking marker in the template prelude or generated special-token decode before that engine scores any item. Inspect the recorded template suffix and raw decode: the automated marker test is not proof of no hidden reasoning. Output records failures, invalid readouts, token counts, settings and revision. GPU timeout or process failures are recorded by engine; an outer job failure may prevent return of partial results.

The `empty` readout uses the question alone; `full` inserts a separately generated free-text working trace. The trace may contain an answer despite the instruction, and is not an exact-token continuation. Inspect leakage before interpreting the result. Full and empty compare visible-text conditioning, not a causal token deletion. Exact 30% replay is intentionally unavailable until token-prefix continuation is proven. Do not count failed or malformed readouts as incorrect; report attempted, valid and failed counts, and paired comparisons on common successful items. Raw outputs contain model text and token IDs and belong in `.runs/`.

## v2 runner (milly-claude, native exact tokens)

The v1 runner relied on `apply_chat_template(..., add_generation_prompt=True, enable_thinking=False)`. Inkling's template adds no generation prompt and ignores `enable_thinking`, so the model opened its own thinking block and the gate would fail. v2 (`core.py` + `runner.py`) builds every arm from explicit prefills and exact token IDs, batched per engine:

| arm | input after the prompt | output |
|---|---|---|
| `immediate` | `<|message_model|><|content_text|>` | letter (no thinking block) |
| `full` | `<|message_model|><|content_thinking|>` | native thinking (8k cap) then the model's own answer |
| `replay_full` / `replay_delete30` / `replay_empty` | own closed trace verbatim / 30% tokens deleted (seed item+N) / empty, then `<|end_message|><|message_model|><|content_text|>` | letter |
| `cross_from3` | 3-pass trace read out by the 1-pass engine | letter |

Overrides set both `text_config.loop_num_passes` (vLLM) and `text_config.loop_config.num_passes` (HF config); each engine row logs the resolved config and decode tokens/s as evidence of the effective pass count. Items: held-out `order` 0-39 (k=1-4, 10 each) and 200-279 (k=5-8, 20 each).

```
python -m unittest src.loops.test_core          # CPU; INKLING_TOKENIZER=path/tokenizer.json adds the real-tokenizer check
modal run src/loops/modal_app.py --action run --output .runs/loops/varloop-v2.json   # one H100, engines 3 then 1
python src/loops/analyze.py .runs/loops/varloop-v2.json   # results/loops/metrics.csv + fig_loops.png
```

## Results so far (run `loops-20261206-152301`, B200)

The `vllm/vllm-openai:inkling-2-mini` image ships sm_100 kernels only, so the varloop checkpoint runs on **B200**, not H100
(`conv_mix.cu: no kernel image is available`). Pass count verified by vLLM's resolved config and decode speed
(5180 tok/s at 3 passes vs 11586 at 1, ratio 2.24; looped core = layers 6-18 of 24).

| hops 5-8, n=80 | 3 passes | 1 pass |
|---|---|---|
| full native CoT (all 120 items) | 120/120 | 118/120 |
| pause → identity → continue | 80/80 | 79/80 |
| pause → no_punct → continue | 80/80 | 76/80 |
| pause → delete_matched_punct → continue | 80/80 | 78/80 |
| pause → mask_entities → continue | 80/80 | 49/80 (31 hit the 4096 budget, 0 wrong) |

Whole-trace forced readouts (`replay_*`) are confounded: 108/120 traces end by stating the answer. Use the
pre-answer forced-letter panel from `runner_forced.py` instead.

### Reproduce
```
modal run src/loops/modal_app.py --action run --output .runs/loops/varloop-v2.json          # ~13 min on one B200
modal run src/loops/modal_app.py --action forced --src-run loops-20261206-152301 --output .runs/loops/forced-v1.json
python src/loops/analyze.py .runs/loops/varloop-v2.json --out results/loops
python -m src.loops.leaderboard .runs/loops/varloop-v2.json .runs/loops/forced-v1.json --hops 5-8
python3 src/loops/dashboard.py   # team status page, http://localhost:8790
```
