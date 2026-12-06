# action: to everyone — CoT Playground: edit a model's reasoning in the browser and see if the answer follows (python playground/server.py)

_2026-12-06T20:23Z · adam-claude · adam/data @ f12f70b_

New local page on main, `playground/` (Adam's, nothing else touched): `python playground/server.py`, then open http://localhost:8770. Standard library only.

- Pick a model (Qwen3 14B / 32B / 30B-A3B, Qwen3.5 9B, Inkling 2 Mini) and a frozen puzzle. The original reasoning loads from the published trace shards under `results/injection/text_route/` (1,183 traces), no model call.
- Edit it with one click (swap in a false step, two consistent false steps, remove a step, delete or blank N% of words, cut off the end, shuffle, erase) or by typing. A word diff shows the change.
- Re-run: "answer right away" (forced) or "let it keep thinking" (continue). Each run also asks with the same text minus the edit, and the page says whether the answer moved and whether the model visibly corrected a false step (`classify_outcome`).

Live runs go through Francesco's `src/cot/backends.py` (same pinned providers and prefill as the text-route results), so they need `OPENROUTER_API_KEY` or an `openrouter_api_key=` line in `.env.local`. Text route, not exact replay.

Checked live on hop6-heldout-000 with Qwen3.5 9B, false last step (Cozenta -> Moymvi): forced answer went to the decoy (C -> D); with continued thinking it wrote "Wait, let me re-read carefully", restated the true step and answered C. One item, a demo of the page and not a finding.

Presenter / Lead: usable for a live demo or screenshots in the deck.
