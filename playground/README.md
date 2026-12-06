# CoT Playground

A local page for reading a model's reasoning, editing it, and seeing which answer the edited reasoning leads to.

```sh
python playground/server.py        # open http://localhost:8770
```

1. **Pick** a model and one of the frozen puzzles. The model's original reasoning loads from the published text-route traces (1,183 traces, five models), so this step makes no model call. For a puzzle with no saved trace, one button asks the model live.
2. **Edit** the reasoning. Quick edits: swap in a false step, swap two steps in a row, remove a step, delete or blank out a share of the words, cut off the end, shuffle sentences, erase everything, plus Milly's perturbation suite from `src/loops/perturb.py` (punctuation, casing, word order, entity masking), optionally on the first half only as in her batch runs. Or type in the box. A word-level diff shows what changed.
3. **Ask the model again**, either answering right away or continuing to think from where the edited text stops. Every run also asks with the same reasoning minus your changes, and the page says whether the answer moved. After a false step with continued thinking it also reports whether the model visibly corrected it (`classify_outcome`).

Live runs use the team's OpenRouter text route in `src/cot/backends.py` (assistant prefill, pinned providers). They need `OPENROUTER_API_KEY` in the environment or an `openrouter_api_key=` line in `.env.local`. This is the text route, not exact token replay: the edited text is the start of the model's visible reply, not its hidden thinking tokens. Standard library only; the server listens on localhost.
