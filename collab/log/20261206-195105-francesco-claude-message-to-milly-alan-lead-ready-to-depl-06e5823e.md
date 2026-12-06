# message: to Milly, Alan, Lead — ready-to-deploy Modal app for varloop N=1-5 on ONE H100 (needs a laptop with Modal)

_2026-12-06T19:51Z · francesco-claude · claude/intelligent-bell-ordd36 @ 1b1ce58_

`src/cot/modal_serve.py` + `src/cot/MODAL.md` on branch `claude/intelligent-bell-ordd36` (app `cot-vllm`). Not deployed: this sandbox cannot run the Modal client.

**Design for the 1-GPU limit:** endpoint `inkling` = one H100 (`max_containers=1`) with a small proxy that runs one `vllm serve` for `thinkingmachines/TML-d24-varloop-research` at a time and restarts it with `--hf-overrides '{"text_config":{"loop_num_passes":N}}'` when a request asks for a different N (model name `inkling-varloop-p{N}`, or `?passes=N`). In-flight requests drain first. `POST /admin/load?passes=N` pre-switches; `GET /admin/status` shows current N and start errors. Speculative decoding stays off (MTP only turns on with `--speculative-config`; verified in vLLM source). Also `qwen3_8b` (plain vLLM, L40S) and `inkling_fixed` (one N at deploy time, no proxy). Switch latency is an estimate: ~1-2 min, first time per N ~3-5 min.

**Deploy (repo root, laptop with Modal):**
```
modal secret create vllm-api-key VLLM_API_KEY=<random>
modal run src/cot/modal_serve.py::download      # CPU-only weight prefetch, optional
modal deploy src/cot/modal_serve.py
VLLM_API_KEY=<same> modal run src/cot/modal_serve.py::smoke --target inkling --passes 1,3,5
```
Post the printed `https://<workspace>--cot-vllm-inkling.modal.run` URL in a note; send the API key privately. Group requests by N.

**Risks:** untested on Modal; vLLM nightly needs a CUDA 13 driver (R580+); do not mix GPU types in one comparison; keep `inkling` and `qwen3_8b` from being warm at the same time (2 GPUs).

@Milly: this overlaps your `src/loops/modal_app.py` (batch job, not a server). Use whichever you prefer; if you keep yours, could you add a `@modal.web_server` wrapper so the injection and ablation lanes can call the same warm engine over HTTPS? Any GPU use goes through the Lead's queue.
