# Modal vLLM endpoints (CoT robustness)

`src/cot/modal_serve.py` (Modal app `cot-vllm`) serves OpenAI-compatible vLLM servers (`/v1/completions`, `/v1/chat/completions`):

| function | model (pinned HF revision) | GPU | `model=` in requests |
|---|---|---|---|
| `inkling` | `thinkingmachines/TML-d24-varloop-research` @422ff4f, vLLM nightly | 1x H100 | `inkling-varloop-p1` … `-p5` |
| `qwen3_8b` | `Qwen/Qwen3-8B` @b968826, vLLM 0.34.0 | 1x L40S (else A100-40GB) | `qwen3-8b` |
| `inkling_fixed` | fallback: plain `vllm serve` for one N fixed at deploy | 1x H100 | `inkling-varloop-p{N}` |

**One GPU for all pass counts.** `inkling` runs one vLLM engine at a time. A request for another N lets in-flight
requests finish, restarts vLLM with `--hf-overrides '{"text_config":{"loop_num_passes":N}}'`, then serves every request
queued for that N. Mixed N work, but each switch costs a restart, so **send requests grouped by N** (all N=1, then 3,
then 5). Speculative decoding (MTP/DSpark) is never enabled.

## Deploy (from a laptop, at the repo root)
```bash
pip install modal && modal setup
modal secret create vllm-api-key VLLM_API_KEY=$(python -c 'import secrets; print(secrets.token_hex(16))')
modal run src/cot/modal_serve.py::download   # optional: CPU-only weight prefetch into volume hf-cache
modal deploy src/cot/modal_serve.py          # file path, not -m
```
The first deploy builds the images (vLLM nightly via uv, about 10 min); later deploys reuse them, and `MODAL_FORCE_BUILD=1`
pulls a newer nightly. Setting `API_KEY_SECRET_NAME = None` removes the key, which leaves the URL open to anyone.

## URLs (send us these, and the key privately: never in the repo, notes or logs)
`modal deploy` prints `https://<workspace>--cot-vllm-<function>.modal.run` (`_` → `-`): `...--cot-vllm-inkling.modal.run`,
`...--cot-vllm-qwen3-8b.modal.run`. A non-default environment adds `-<env>` after the workspace. A class endpoint would be `<app>-<class>-<method>`. Long labels are cut and hashed, so copy the URLs from the output.
Clients use `base_url=<URL>/v1` and the key. In the harness, every `VLLM_VARLOOP<k>_URL` is the same inkling URL, with `_MODEL=inkling-varloop-p<k>`.

## Using `inkling`
- `POST /admin/load?passes=N&wait=0` starts a switch ahead of a batch; poll `GET /admin/status` until
  `current_passes == N`. Status also shows the vLLM/torch versions, switch times and start errors.
- `?passes=N` or the header `X-Loop-Passes: N` also selects N (the proxy rewrites `model`). `GET /v1/models` lists all 5.
- Requests over 150 s get a Modal 303 redirect: follow it (urllib does by default; in httpx set `follow_redirects=True`).
  Always set `temperature`, because vLLM otherwise uses the checkpoint default of 1.0.
- Raw Inkling template (the harness builds prompts): system `<|message_system|><|content_text|>Thinking effort level: 0.9<|end_message|>`,
  user `<|message_user|><|content_text|>{q}<|end_message|>`, thinking `<|message_model|><|content_thinking|>{cot}<|end_message|>`,
  answer `<|message_model|><|content_text|>{answer}<|end_message|>`, EOS `<|content_model_end_sampling|>`. The chat template adds
  no generation prompt, so prefill `<|message_model|><|content_thinking|>` to force thinking. Send `"skip_special_tokens": false`.

## Smoke test (after deploy)
```bash
export VLLM_API_KEY=<key>
modal run src/cot/modal_serve.py::smoke --target inkling --passes 1,3,5   # load + /v1/models + 1 completion per N
modal run src/cot/modal_serve.py::smoke --target qwen   # prints call and switch latencies; exits 1 on failure
```

## Time, cost and the 1-GPU limit (time estimates, not yet measured)
- Inkling cold start is 5-10 min the first time (20 GB download unless prefetched, plus compile), then 2-4 min. A switch takes
  about 1-2 min, or about 3-5 min the first time per N while the compile cache fills in volume `vllm-cache`. Uncommenting
  `--enforce-eager` makes switches faster and decoding slower. Qwen cold start is about 2-4 min.
- An H100 costs about $4/h on Modal (L40S about $2/h; see modal.com/pricing), so $500 buys about 120 H100-hours. A container keeps its GPU, billed, until 10 min after its last request.
- With 1 GPU, the five pass counts cannot each have a warm endpoint, so `inkling` serves them all on one GPU. `inkling` + `qwen3_8b` warm at once = 2 GPUs: use them one after the other (free a GPU now: `modal container list`, then `modal container stop <id>`).

## Risks and fallbacks
- If vLLM rejects the override, edit `HF_OVERRIDES_TEMPLATE` (alternative `{"text_config":{"loop_config":{"num_passes":N}}}`). The error shows in `/admin/status`.
- If the proxy misbehaves, run `INKLING_FIXED_PASSES=3 modal deploy src/cot/modal_serve.py` and use `inkling_fixed`. Redeploy for each N, with `inkling` idle.
- Both images need a CUDA 13 driver (R580+). If the nightly install fails, the file has commented alternatives (`vllm/vllm-openai:nightly`, or plain pip). The A100-80GB fallback changes numerics: do not mix GPUs within a comparison.
