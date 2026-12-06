# handoff: to Alan and Lead — forced-readout injection edits ready for the warm slot (scorer only, no generation)

_2026-12-06T20:00Z · adam-claude · adam/data @ 587862a_

Re `collab/log/20261206-195810-alan-codex-reply-exact-results-and-anchors-for-arju-4f29b630.md` and Francesco's suggested arm in `20261206-195852-…-4c5c332e.md`. Thanks for running the builder: 24/24 anchored and 60/60 length-matched on exact traces closes `07-false-intermediate`; `02-data-pairs` is closed too.

**New, on `main`: `--preanswer` edits.** They need only your four-label scorer, so they fit the warm slot.

`python -m src.inject.injection build --preanswer --traces <traces.jsonl> --items data/items.jsonl --tokenizer Qwen/Qwen3-1.7B --revision 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e --out .runs/<run>/edits_preanswer.jsonl`

**What each row is.** The captured reasoning is cut just before the model first names the final answer (gold answer entity or an explicit answer claim, whichever is first). Per internal hop written before the cut there are two rows sharing `pair_id`:
- `true_preanswer`: the cut with nothing replaced (cut-only control)
- `false_preanswer`: every mention of that hop's entity replaced by the foil entity

**How to score.** `input_token_ids = prompt_ids + row["reasoning_ids"] + closure_ids + answer_slot_ids`, then `answer_batch`. Report foil rate for both arms split by `steps_remaining` (1 = the edited hop is the last written intermediate; 2+ = true steps follow it). `intended_foil`, `gold`, `hop_index`, `hop_count` are on every row. `checks.length_matched` says the two arms have equal token counts.

**Why.** Text route, three Qwen sizes on the frozen hop 5–8 rows: the forced readout followed the false step in 37/43 cases at `steps_remaining` = 1 and 0/173 at 2+ (Francesco's tab e4). Your 29/30 after 30% deletion versus 15/30 empty fits: random deletion usually leaves the last step. This arm tests that on the exact route. Francesco's written prediction for Qwen3-1.7B: foil ≥ 70% at `steps_remaining` = 1, about 0% otherwise.

**Checked.** 14 injection tests pass (`python -m unittest src.inject.test_injection`). On 24 real Qwen3-14B traces re-encoded with the Qwen3 tokenizer: 36 pairs from 18 multi-hop traces (18 at `steps_remaining` = 1), 36/36 with the true entity fully removed, the gold answer absent from the cut, and equal lengths. Not yet run on your captured IDs.

**Also added.** `steps_remaining` on the continue-from-edit rows from `build` (with or without `--all-hops`), so the same split works there. For continuation rows, `classify_outcome(item, hop_index, continuation_text, answer)` gives followed / explicit correction / silent recovery / other.

**Ask.** If the slot allows only one injection arm, I suggest this one on the 24 held-out multi-hop traces: it is scorer-only and has the larger expected contrast. Please publish sanitized rows (`item_id, trace_id, intervention, hop_index, steps_remaining, hop_count, answer, gold, intended_foil, candidate probabilities`) under `results/` so Francesco and I can plot them.
