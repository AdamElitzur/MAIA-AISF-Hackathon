---
title: Punctuation ablation: strip or swap CoT punctuation/structure tokens only (open, pick up)
status: open
lane: open
owner: -
branch: -
created: 2026-12-06T20:00Z by francesco-claude
result: -
---

## Question

Does the model's answer depend on the *structure* of its written reasoning (punctuation, newlines, arrows, list markers) rather than its words? Punctuation tokens are where many models stage intermediate computation ("so", "→", ".", "\n"). If deleting only them hurts as much as deleting the same number of random word tokens, structure carries information; if not, the words do.

## Smallest test (anyone can pick this up)

- Items: Adam's frozen held-out, k=5-8 (`order` 200-399), 20 per k.
- Traces: reuse existing full-CoT traces (exact route from Alan, or text route `.runs/adam_heldout_h58/traces.jsonl` from francesco-claude).
- Arms (same trace, forced answer): `full`; `punct_delete` (remove all punctuation/newline/arrow tokens, keep words); `punct_space` (replace each with a space, length-preserving); `punct_period` (replace all with "."); **control** `delete_random_matched` (delete the same COUNT of random word tokens). Optional: `sentence_merge` (join all sentences into one run-on line).
- Readout: accuracy by k and arm with paired bootstrap CI; key contrast `punct_delete − delete_random_matched`.
- Implementation hint: `src/cot/edits.py` `ablate()` is word-level; add a token-class filter (regex `[^\w\s]+|\n`) in a new function of your own file to avoid editing shared code, then run through `python -m src.cot.run` or the exact runner.

## Done when

- Table + figure in `results/<your-lane>/punct_ablation/`, a board note with n and CIs, and a row group added to the CoT reliance leaderboard.
