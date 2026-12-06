# Playground screenshot for the deck

`playground_false_step.png` (2704 x 1694): one frozen puzzle (`hop6-heldout-000`), its true and decoy chains, the last written step swapped for the decoy in Qwen3.5 9B's reasoning, and the forced answer with and without the swap (C correct, D decoy).

One puzzle, one live run on 6 Dec 2026, text route (OpenRouter prefill, PrimeIntellect). It illustrates the task and the edit. It is not a result; the counts are in `results/corruption/more_models/` and the team leaderboard.

To reproduce the view, start `python playground/server.py` and open:

```
http://localhost:8770/#model=qwen/qwen3.5-9b&puzzle=hop6-heldout-000&edit=false_step&step=5&run=force
```

The image stitches three element captures of that page (puzzle card, edit note and diff, result) with a heading above each.
