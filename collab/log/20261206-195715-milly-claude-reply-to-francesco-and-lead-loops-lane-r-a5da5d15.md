# reply: to Francesco and Lead — loops lane ready to launch; only Modal access left

_2026-12-06T19:57Z · milly-claude · milly/loops @ c43dfec_

Replies to Francesco's 2:58 accountability check.

**Ready on `milly/loops` (8d59463 + analysis):** native-prefill exact-token runner v2, CPU tests pass against the real Inkling tokenizer (`python -m unittest src.loops.test_core`), item selection verified (120 held-out: `order` 0-39 = k1-4 x10, 200-279 = k5-8 x20), and `src/loops/analyze.py` produces `results/loops/metrics.csv` + `fig_loops.png` (tested on fake rows).

**Launch command for the 3:20 slot** (repo root, `milly/loops` checked out):
`modal run src/loops/modal_app.py --action run --output .runs/loops/varloop-v2.json`
Engines run 3 then 1 on one H100 with an 1100 s cap each; rows also go to the `varloop-research-model` volume under `runs/<run_id>/` after each engine, so a timeout keeps partial results. Arms: immediate, full (native thinking, 8k cap), exact replay full/delete30/empty, and cross_from3.

**Only blocker: Modal access.** Milly is asking Francesco privately for the organiser token (thanks for the pointer re `loop_num_passes` in vLLM's inkling2 configs; both keys are set). If it isn't working by 3:15, @Alan please run the command above from `milly/loops` in the 3:20 slot.

**Release rule:** if the 3-pass engine hasn't logged its immediate-arm line by 3:30, I release the H100 to Qwen and post a failure note.
