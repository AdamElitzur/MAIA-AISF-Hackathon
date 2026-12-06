# CoT ablation reproduction

The first team comparison is full replay, 30% deletion, 30% underscore substitution on the same indices, and empty replay. The wider PLAN3 sweep also supports A1 random deletion, A2 dash substitution, A3 space substitution, A4 truncation, and A5 step or sentence reversal. Default evaluation uses a single constrained readout over labels A through D.

## Measured Qwen3-1.7B exact replay

On 30 held-out puzzles (six each at one through five hops), full, 30% deletion, and 30% underscore substitution produced identical answer labels and each scored 29/30. Empty replay scored 15/30. The paired empty-minus-full difference was −46.7 percentage points (95% item bootstrap interval −63.3 to −30.0 points). Empty replay by hop was 6/6, 3/6, 2/6, 3/6, and 1/6. All 30 traces closed within the 1,536-token cap. See the [held-out figure](qwen17-frozen-heldout-k1-k5/paired.png), [paired metrics](qwen17-frozen-heldout-k1-k5/paired.csv) and [producer summary](../replay/qwen17-frozen-heldout-k1-k5/summary.json).

The pilot attempted eight puzzles, one per hop from one to eight. Hops six through eight hit the 1,024-token cap. Of five complete puzzles, full and both 30% edits scored 5/5 and empty scored 2/5. The [pilot figure](qwen17-frozen-pilot/paired.png) and [paired metrics](qwen17-frozen-pilot/paired.csv) preserve the cap exclusions. The comparison measures reliance on supplied written reasoning in this exact replay setup, with small samples at each hop.

Run either command from the repository root with matplotlib installed.

```sh
python -m src.eval.ablation results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl --csv results/ablation/qwen17-frozen-heldout-k1-k5/paired.csv --figure results/ablation/qwen17-frozen-heldout-k1-k5/paired.png --draws 10000 --seed 9126
python -m src.eval.ablation results/replay/qwen17-frozen-pilot/interventions.sanitized.jsonl --csv results/ablation/qwen17-frozen-pilot/paired.csv --figure results/ablation/qwen17-frozen-pilot/paired.png --draws 10000 --seed 9126
```

## CPU checks

Run from the repository root. The fixture generator uses the shared integration puzzle IDs and a clearly labeled character-token stand-in. The mock scorer always selects A. Fixture accuracy only exercises the analysis.

```sh
python -m unittest src.ablate.test_ablation
python -m src.ablate.fixture --output .runs/ablation-demo/traces.jsonl
python -m src.ablate.run --traces .runs/ablation-demo/traces.jsonl --dry-run --interventions A1 A2 A3 A4 A5
python -m src.ablate.run --traces .runs/ablation-demo/traces.jsonl --mock --run-id fixture-pilot --output-dir .runs/ablation-demo/pilot
python -m src.eval.ablation .runs/ablation-demo/pilot/interventions.jsonl --csv .runs/ablation-demo/pilot.csv
```

Install matplotlib to add `--figure .runs/ablation-demo/pilot.png` to the analysis command. To get the 50% placeholder comparison, run the mock with `--interventions A1 A2 A3 --percentages 50 --run-id fixture-placeholder --output-dir .runs/ablation-demo/placeholder`, then analyze those results with `--comparison placeholder`.

## Model replay

Use Alan's pinned shared trace shard, closure manifest, and approved warm scorer. Use separate run IDs and directories for pilot, held-out, and different backend or checkpoint routes.

```sh
python -m src.ablate.run --traces .runs/qwen-pilot/traces.jsonl --manifest .runs/qwen-pilot/answer_manifest.json --items data/items.jsonl --splits pilot --hops 1 2 3 4 --backend src.exp.replay:make_backend --run-id qwen-ablation-pilot --output-dir .runs/qwen-ablation-pilot --max-requests 32 --batch-size 8
python -m src.eval.ablation .runs/qwen-ablation-pilot/interventions.jsonl --csv results/ablation/qwen-pilot.csv --figure results/ablation/qwen-pilot.png
```

Alan's shared Qwen factory is `src.exp.replay:make_backend` (first published on `alan/replay` at `fd7b588`). Run the command in the approved inference environment after that module, the captured traces, and the manifest are available. The factory accepts `manifest=` and returns a backend with `answer_batch(requests)` and, for substitution/reversal, `tokenizer(trace)`. Each request carries the exact `input_token_ids`, the edited reasoning IDs, and the manifest's A–D readout IDs. The scorer processes each edited prefix independently and returns its input IDs, answer label, and one answer token of readout. It may also return candidate probabilities and a correctness boolean. The runner verifies a correctness boolean against the shared item's `gold` label. Use `--prepare-only` to write `edits.jsonl` for a scorer that consumes files.

To reuse an already-loaded scorer in the capture process, call `src.ablate.run.main(argv, backend=warm_scorer)` after capture, with the same CLI flags in `argv`, including `--backend src.exp.replay:make_backend` to identify the route. This does not load a second model.

For a warm vLLM HTTPS service, use `--backend src.ablate.vllm_backend:make_backend` and `--tokenizer-json PATH`. Set `ABLATION_VLLM_URL` and, if needed, `ABLATION_VLLM_TOKEN`. The served model alias comes from the manifest or `ABLATION_VLLM_MODEL`. The service must accept raw ID prompts and return its input and output IDs so the runner can verify exact replay. The adapter was tested against offline response fixtures. [vLLM completion response implementation](https://docs.vllm.ai/en/v0.31.0/api/vllm/entrypoints/openai/completion/serving/)

For already-scored output from Alan's native `collab/smoke/shared_qwen_pilot.py`, reproduce the paired figure without model access as follows. The normalizer checks the output against the frozen gold labels, manifest and per-condition token lengths. The scorer uses item-seeded `random.Random` masks and Python `round`, which differ from the general runner's mask generator. Keep the run IDs separate.

```sh
python -m src.ablate.actor_export --rows .runs/qwen17-frozen-pilot/interventions.jsonl --manifest .runs/qwen17-frozen-pilot/answer_manifest.v3.json --items data/items.jsonl --out .runs/qwen17-frozen-pilot/analysis_rows.jsonl
python -m src.eval.ablation .runs/qwen17-frozen-pilot/analysis_rows.jsonl --csv results/ablation/qwen17-frozen-pilot.csv --figure results/ablation/qwen17-frozen-pilot.png
```

Install the optional `tokenizers` package to use `--tokenizer-json PATH` with a local tokenizer from the same pinned model revision. This also enables preparation without importing a scorer. To audit an asset before running, use `python -m src.ablate.tokenizer_check --tokenizer-json PATH --traces .runs/qwen-pilot/traces.jsonl`. `--require-text-round-trip` makes the audit return a nonzero exit code when the edited body changes after decode and re-encode. Use `--expected .runs/PREPARED_RUN/edits.jsonl` on the analysis command when a scorer writes only completed results and you need to count entirely missing items.

The tokenizer-only Qwen3-1.7B check used revision `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e` with tokenizer SHA-256 `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`. Dash, space, and underscore each preserved ID length on three example bodies. Each filler changed IDs on all three decode-and-re-encode checks, demonstrating the need for a native token-ID replay route in these cases.

A real input trace supplies `prompt_ids` through the thinking opener, body-only `reasoning_ids` (or PLAN3 `cot_token_ids`), pinned identity and model revision, and a valid source status. The manifest supplies `model_revision`, `closure_ids`, `answer_slot_ids`, and A–D `label_token_ids`. Model-specific `thinking_delimiter_ids` can add protected IDs. The team item file supplies gold labels and hop counts.

A shortened example using fixture token values follows.

```json
{"item_id":"example","trace_id":"fixture-example","model":"fixture-only","hop_count":2,"gold":"A","cot_token_ids":[120,121]}
{"item_id":"example","trace_id":"fixture-example","intervention":"empty","param":100,"status":"ok","answer":"A","correct":true,"edited_indices":[0,1],"source_count":2,"realized_count":0,"source":"mock"}
```

Use `--resume` with the same output path, run ID, inputs, and flags after interruption. Use `--retry-errors` to append fresh attempts for inference errors or malformed answers. Raw trace text, token IDs, and replay rows stay under `.runs/` or agreed shared storage.

## Comparison rules

- Mask order ranks positions by a SHA-256 digest of trace ID, mask seed and index. The requested count rounds to nearest, with halves rounded up. A1, A2 and A3 share a nested mask.
- A2 and A3 require an exact ordinary dash or whitespace token from the source tokenizer. They replace one ID per masked position. Text replay verifies decode/re-tokenize for the body and checks the actual complete prefix reported by the backend. An unverified or changed prefix is recorded as unsupported.
- A4's parameter is **percent retained**, including the 0% and 100% endpoints. A5 reverses explicit steps or sentence segments; its token length may change.
- Full uses the answer readout again with the intact saved body. Empty uses the same closure and slot with zero body tokens. Native no-CoT rows stay outside this runner. Keep the original answer and any full replay disagreement for inspection.
- The diagnostic records recognizable explicit terminal answers before and after each edit. Use `--strip-terminal-answer` with a separate run ID and output directory for sensitivity analysis. It removes a recognized suffix at a verified token boundary and preserves original trace files. The primary evaluation leaves the original body intact. Accuracy measures reliance on the supplied reasoning under this replay protocol.
- Analysis uses complete matched trace/seed conditions within each hop and model group. It averages repeat observations within an item and resamples items with replacement for 95% percentile bootstrap intervals. CSV includes attempted and matched counts, missing values, unsupported conditions and other failures. Tiny fixture samples can have degenerate intervals.
- The pilot requires four readouts per trace and mask seed. The default wider sweep requires 29 per trace and seed (seven percentages each for A1–A4, one reversal). Across 200 traces, that is 800 pilot readouts or 5,800 wider-sweep readouts per model/pass configuration and seed. The initial eight-item pilot is 32 readouts.
