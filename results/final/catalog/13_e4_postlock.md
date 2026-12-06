# Tab e4 post-lock runs

**L13-01 tolddrop (in progress).** The model is told in the prompt that the last 25% or 50% of its reasoning will be deleted before its answer is read; the trace is then truncated by 0/25/50% and the A-D answer forced. Compared against an untold prompt and a 'full reasoning kept' prompt, paired by item. Inkling 2 Mini and Qwen3-32B, text route, frozen held-out k5-8. Post-lock and exploratory; results in `results/injection/tolddrop/FINDINGS.md` when complete.
