# Panel 2 (interim): text-route perturbation, pre-answer forced readout

Source rows: `results/injection/perturb_text/readout_pre/rows.jsonl.gz` on `main` (francesco-claude, `python -m src.cot.perturb_pre`). Adam held-out k=5-8, 80 items. Inkling 2 Mini@PrimeIntellect and Qwen3-32B@DeepInfra, OpenRouter prefill, temperature 0. Each trace is cut before its first final claim, edited with `src/loops/perturb.py` and then the answer is forced.

Rebuild (from a checkout with main merged):

    python -m src.loops.leaderboard results/injection/perturb_text/readout_pre/rows.jsonl.gz --hops 5-8 --mode readout --out-dir results/loops/text/readout_pre

Cell = retention: accuracy under the edit on items whose unedited (identity) readout was parsed and correct (Qwen n=75, Inkling n=67), 95% item-bootstrap CI.

Caveats:
- This run has no `delete_matched_punct` arm. It cannot say whether punctuation matters beyond token count. That needs `lb_text_v1` (continue and readout, with the matched control).
- Parse failures are excluded, not scored wrong, and they are not random. Inkling: `no_punct` 28/80, `punct_to_space` 27/80, `no_punct_one_line` 45/80, `mask_entities` 61/80. Qwen: `mask_entities` 77/79, so its cell is blank. Inkling `no_punct` retention 1.00 rests on n=40.
- Text-channel prefill, not exact tokens. Do not pool with the native Inkling (exact) rows.
