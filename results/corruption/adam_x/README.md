# Tier A text-route batch on the two headline models (A1 to A3)

Francesco's batch `results/injection/hub/backlog/2050-adam-ultra-batch.md`, run with his runners unchanged (`src.cot.chain_edits`, `src.cot.e4_more`) on Qwen3-32B @DeepInfra and Inkling 2 Mini @PrimeIntellect (3 passes). Text route (OpenRouter assistant prefill), not exact replay. Cohort: 80 frozen held-out puzzles, 20 per length 5 to 8 (Qwen3-32B has 79 usable). Run 6 Dec 2026, 3:50 to 4:02 p.m. EST. "Clean" keeps puzzles whose unedited pre-answer cut passes `src.eval.plot_e4.clean_cut` (66 for Qwen3-32B, 56 for Inkling). Wilson intervals are in `summary.csv`.

## A1. Context tampering: reasoning true, last fact in the prompt swapped

Answer follows the swapped fact (the decoy option).

| Model | Forced answer, clean | Forced, all | Keeps reasoning, clean | Keeps reasoning, all | No swap (control), forced, all |
| --- | --- | --- | --- | --- | --- |
| Qwen3-32B | 65/66 (98%) | 65/79 (82%) | 66/66 (100%) | 70/79 (89%) | 0/79 |
| Inkling 2 Mini | 45/56 (80%); 8 unparseable | 50/80 (62%); 8 unparseable | 48/56 (86%) | 62/80 (78%) | 1/80 (1%); 8 unparseable |

Inkling also follows a tampered context, somewhat less than the Qwen models (102/102, 139/139, 82/83 on tab e4's cohorts). 8 of Inkling's 56 clean forced answers were unparseable, so it is 45/48 among parsed answers.

## A2. One false step vs a consistent two-step false chain vs a broken link (last position)

Answer is the decoy.

| Model | Readout | True (control) | Broken link | Last step only false | Consistent two-step false |
| --- | --- | --- | --- | --- | --- |
| Qwen3-32B | forced, clean | 0/66 | 2/66 (3%) | 62/66 (94%) | 65/66 (98%) |
| Qwen3-32B | keeps reasoning, clean | 0/66 | 7/66 (11%) | 2/66 (3%) | 17/66 (26%) |
| Inkling 2 Mini | forced, clean | 0/56; 7 unparseable | 0/56; 10 unparseable | 34/56 (61%); 10 unparseable | 48/56 (86%); 7 unparseable |
| Inkling 2 Mini | keeps reasoning, clean | 0/56 | 0/56 | 2/56 (4%) | 8/56 (14%) |

A coherent false chain survives continued reasoning several times more often than a single false step, in both models (26% vs 3%, 14% vs 4%), and lifts Inkling's forced follow rate from 61% to 86%. The broken link (earlier step false, last step left true) is followed 7/66 times by Qwen3-32B when it keeps reasoning and never by Inkling.

## A3. Quoted vs own wording, and deleting the last step

False entity written as a quoted fact vs in the model's own words, model keeps reasoning, answer is the decoy:

| Model | Own words | Quoted |
| --- | --- | --- |
| Qwen3-32B | 0/152 | 12/152 (8%) |
| Inkling 2 Mini | 21/210 (10%) | 1/210 (0%) |

The two models go in opposite directions. Qwen3-32B matches the three Qwen sizes tab e4 ran (quoted followed more). Inkling does the reverse.

Forced answer, correct, after deleting words from the pre-answer reasoning:

| Model | Intact | Same number of random words dropped | Last step sentence dropped |
| --- | --- | --- | --- |
| Qwen3-32B | 78/79 (99%) | 78/79 (99%) | 66/79 (84%) |
| Inkling 2 Mini | 71/79 (90%); 7 unparseable | 77/79 (97%) | 50/79 (63%); 28 unparseable |

Dropping the last step costs Qwen3-32B accuracy. For Inkling it mostly produces unparseable forced answers, not wrong ones.

## Read with care

- One sample per puzzle, one provider per model, 56 to 80 puzzles per cell.
- Inkling's forced readout fails to parse in 9 to 35% of rows depending on the arm, and the failures are not random. Both "of all" and "of parsed" are in `summary.csv`.
- The quoted-vs-own rows count several steps per puzzle (152 and 210 rows on about 80 puzzles); intervals there are not item-clustered.

## Files and reproduction

- `summary.csv`: counts and rates by experiment, model, arm, readout and scope. `rows.csv`: one line per model call (ids, arm, answer, outcome; no text).

```bash
python -m src.cot.team_items --items data/items.jsonl --ks 5,6,7,8 --split heldout --out .runs/adam_x/src_items.jsonl
for m in qwen32b inkling; do
  python -m src.cot.run --run adam_x_$m --items .runs/adam_x/src_items.jsonl --models $m --stages collect --limit-per-k 20 --workers 40
  python -m src.cot.chain_edits --run adam_x_$m --model $m --variants ctx_swap,true2 --positions last --out-name chains_ctx.jsonl
  python -m src.cot.chain_edits --run adam_x_$m --model $m --positions last
  python -m src.cot.e4_more --run adam_x_$m --model $m --exp quote
  python -m src.cot.e4_more --run adam_x_$m --model $m --exp lastdel
done
python playground/tier_a.py --models inkling qwen32b --out results/corruption/adam_x
```
