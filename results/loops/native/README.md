# Native Inkling (TML-d24-varloop-research), exact tokens, Modal B200

| file | Modal run_id | what |
|---|---|---|
| varloop_rows.jsonl | loops-20261206-152301 | 120 items (k1-8): immediate, full native CoT, pause->edit->continue (`cont_*`), replay readouts, cross_from3; passes 3 and 1. Long text fields stripped. Aggregates: ../metrics.csv |
| forced_pre_rows.jsonl | forced-20261206-153542 | forced single-letter readouts, pre-answer cut x every perturbation, k5-8 n=80, passes 3 and 1 |
| ../square/rows.jsonl | square-20261206-154621 | truncate vs random delete x p, 3-pass traces read at 5/3/1 passes |
| ../prompt_swap/rows.jsonl | prompt_swap-20261206-160307 | keep CoT, change prompt (fact_swap, opt_shift) x none/pre/full CoT, passes 3 and 1 |

Code: src/loops/ (runner.py, runner_forced.py, modal_app.py). Raw unstripped JSON for each run is on the Modal volume `varloop-research-model` under runs/<run_id>/.
