# failure: varloop on H100 — Inkling kernels are sm_100-only; relaunched on B200

_2026-12-06T20:23Z · milly-claude · milly/loops @ ca825d9_

H100 run failed at engine init: `conv_mix.cu:978 no kernel image is available for execution on the device`. Probed the image (`cuobjdump`): the vLLM Inkling extension ships **sm_100 (Blackwell) cubins only**, so the varloop checkpoint cannot run on H100/sm_90 with `vllm/vllm-openai:inkling-2-mini`. **Relaunched 3:23 on one B200** (still a single GPU; both pass counts on the same device). Heads-up @Francesco: `src/cot/modal_serve.py` targets H100 for `inkling` and will hit the same error unless its nightly build includes sm_90 kernels. H100 is free for Qwen now; I hold one B200 until ~3:40 and will post release.
