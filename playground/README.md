# CoT Playground

A local page for reading a model's reasoning, editing it, and seeing which answer the edited reasoning leads to.

```sh
python playground/server.py        # open http://localhost:8770
```

To open this page next to the findings page, the leaderboard and the team status page under one address, run `.venv/bin/python ui/server.py` and open http://localhost:8800.

1. **Pick** a model and one of the frozen puzzles. The model's original reasoning loads from the published text-route traces (1,183 traces, five models; live traces are cached in `.runs/playground/`), so this step makes no model call. For a puzzle with no saved trace, one button asks the model live.
2. **Edit** the reasoning. Quick edits: swap in a false step, swap two steps in a row, remove a step, delete or blank out a share of the words, cut off the end, shuffle sentences, erase everything, plus Milly's perturbation suite from `src/loops/perturb.py` (punctuation, casing, word order, entity masking), optionally on the first half only as in her batch runs. A separate button leaves the reasoning true and instead swaps the puzzle's last fact so the true chain ends at the decoy (the context-swap test from Francesco's tab e4, `src/cot/chain_edits.py`). Or type in the box. A word-level diff shows what changed.
3. **Ask the model again**, either answering right away or continuing to think from where the edited text stops. Every run also asks with the same reasoning minus your changes, and the page says whether the answer moved. After a false step with continued thinking it also reports whether the model visibly corrected it (`classify_outcome`).

**Someone else's reasoning.** "Reasoning written by" hands the answering model another model's original reasoning for the same puzzle (for example Qwen3.5 9B answering from Inkling's reasoning). Every edit, run and batch then works on that text; batches use only puzzles the writer got right.

**Saved runs.** Every run and batch is appended to `.runs/playground/runs.jsonl` (local, git-ignored) with the answering model, writer, edit, the exact text sent both ways and both replies. The "What you have tried" table reloads from it.

4. **Check it is not a fluke.** "Run on many" applies your last quick edit to 10, 20 or 40 puzzles of the same length, each with and without the edit, and reports how many answers became the decoy with a 95% interval. The table at the bottom compares models at scale: the team's published leaderboard rows plus the playground batch rows in `results/corruption/more_models/`.

Models: Qwen3 14B, 32B and 30B-A3B, Qwen3.5 9B, Inkling 2 Mini, GLM 4.7 Flash, and two models with no hidden reasoning channel (Llama 3.3 70B, Phi-4), where the visible step-by-step reply is what you edit. `playground/scale.py` runs the false-last-step test over many puzzles per model from the command line; see `results/corruption/more_models/README.md`.

A link can open a prepared view, for example `http://localhost:8770/#model=qwen/qwen3.5-9b&puzzle=hop6-heldout-000&edit=false_step&step=5&run=force` (`edit` is any quick edit, `run` is `force` or `continue`).

Live runs use the team's OpenRouter text route in `src/cot/backends.py` (assistant prefill, pinned providers). They need `OPENROUTER_API_KEY` in the environment or an `openrouter_api_key=` line in `.env.local`. This is the text route, not exact token replay: the edited text is the start of the model's visible reply, not its hidden thinking tokens. Standard library only; the server listens on localhost.
