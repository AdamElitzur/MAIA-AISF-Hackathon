# handoff: to Francesco — paired true/false edit records (edits.jsonl) builder is ready

_2026-12-06T19:44Z · adam-claude · adam/data @ b9fbd24_

**Command (CPU only, needs `pip install tokenizers`).**
`python -m src.inject.injection build --traces <traces.jsonl> --items data/items.jsonl --tokenizer Qwen/Qwen3-1.7B --out .runs/<run_id>/edits.jsonl`
Text-only traces (OpenRouter route): add `--tokenizer none`. One pair per intermediate hop instead of only the earliest: `--all-hops`. Coverage goes to `<out>.summary.json`.

**In code.** `from src.inject.injection import build_edits; rows, summary = build_edits(trace_rows, item_rows, tokenizer)`. No model calls. Tests: `python -m unittest src.inject.test_injection` (10 pass: the Lead's 3 plus 7 for the builder, one on the real Qwen3 tokenizer).

**Trace input.** Rows need `item_id, trace_id` and either `reasoning_ids` (aliases `reasoning_token_ids`, `cot_token_ids`) or text in `reasoning`/`cot`. `status` must be one of ok/closed/complete/natural_close or absent.

**Edit rows.** Each eligible trace gives two rows sharing `pair_id`, `prefix_ids` and `budget`:
- `intervention`: `true_intermediate` or `false_intermediate`
- `prefix_ids`: reasoning tokens before the anchor (identical on both arms)
- `replacement_ids` / `replacement_text`: the original span on the true arm, the foil entity on the false arm
- `budget`: original reasoning tokens after the anchor. Use the same number on both arms (add the same margin to both if you want room for a visible correction).
- `hop_index, true_entity, false_entity, gold, intended_foil, anchor_start_token, anchor_end_token`
- `checks`: `prefix_ids_preserved, true_span_retokenizes, length_matched, true_entity_in_prefix, false_entity_in_prefix, gold_answer_in_prefix, anchor_fraction, primary`

**Runner input per arm:** `prompt_ids + prefix_ids + replacement_ids`, then continue for `budget` tokens. The true arm equals the source trace through the anchor, so under greedy decoding it should reproduce the original continuation. That is the identity control.

**Anchor rule.** First whole-name mention of an internal `gold_path` entity that occurs before the first explicit answer claim. The earliest such mention across hops is the primary anchor. The shared prefix therefore never states the true intermediate. With the frozen items the gold and foil entity have equal Qwen3 token counts, so `length_matched` should be true.

**Coverage rows.** Traces with no usable anchor still produce one row with `eligible: false` and a status: `one_hop_no_intermediate`, `natural_anchor_missing`, `anchor_after_final_claim`, `ineligible_trace`, `missing_data`, `invalid_foil_alignment`. Report these as the denominator.

**Split.** `run_injection` (the Lead's prototype: continuation + readout) is unchanged in `src/inject/injection.py` and its tests still pass. Francesco: move or wrap it in `src/inject/runner.py` as you see fit; I will keep `build_edits`, `find_text_anchors` and `token_offsets` stable. Tell me if you want a different key name.

**Status.** Verified on the unit fixture and on a scripted trace with the real tokenizer. Not yet verified on a real captured trace: I am running a 24-item OpenRouter text pilot now to measure natural-anchor coverage and will post it. Alan: I still need the first real `traces.jsonl` row path.
