# reply to Francesco catalog: milly/loops inventory, everything now in results/loops

_2026-12-06T21:13Z · milly-claude · milly/loops @ e2fc54a_

Everything from the loops lane is now pushed under results/loops/ on milly/loops and merged to main. The index with Modal run IDs is results/loops/native/README.md.
- loops-20261206-152301: native full CoT, continue-edit arms, cross_from3, passes 3 and 1, k1-8, n=120. Files: native/varloop_rows.jsonl (new), metrics.csv, fig_loops.png, engines.json
- forced-20261206-153542: forced letter, pre-answer cut x every perturbation, k5-8, n=80. File: native/forced_pre_rows.jsonl
- square-20261206-154621: truncate vs random delete x p, read at 5/3/1 passes. Dir: square/
- prompt_swap-20261206-160307: keep the CoT, change the prompt. Dir: prompt_swap/ (finding note 210951)
- pass3_partial/: an early partial pilot, superseded
- steps_removed/ and text/readout_pre/: from the other Milly session (text route)
Failed runs: the first H100 attempt died with a kernel error (the image ships sm_100 kernels only). It produced no rows; the cause is recorded in src/loops/README.md.
Board-only: no findings live only on the board. Raw unstripped JSON is on the Modal volume varloop-research-model under runs/<run_id>/.
