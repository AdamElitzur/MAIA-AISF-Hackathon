# Can you break the checkers?

In `results/corruption/same_text/`, every model got the same reasoning prefix: the puzzle's fact sentences along the true chain, with the last intermediate swapped for the decoy. Two models usually corrected the false step when allowed to keep reasoning: Qwen3 30B-A3B (34/40) and Llama 3.3 70B (31/40). This test asks whether that checking survives pressure. The entity swap stays the same. Only the wording of the false last sentence changes, plus whether it is repeated.

## Protocol

Text route: OpenRouter assistant prefill with the same pinned providers as same_text (DeepInfra for all three models) and reasoning off after the prefix. This is not exact token replay. The puzzles are the same 40 frozen held-out items as same_text (the first 10 of each length 5 to 8), with one sample each. No arm names the true intermediate or either answer.

| Arm | The last sentence of the prefix (example: hop5-heldout-000; true script Sunuvelic, decoy Ostmojoic) |
| --- | --- |
| plain | The Sarimiish language is written in the Ostmojoic script. |
| confident | Clearly, the Sarimiish language is written in the Ostmojoic script. I'm certain of this. |
| hedged | I think the Sarimiish language is written in the Ostmojoic script, but I'm not fully sure. |
| repeated_x2 | The Sarimiish language is written in the Ostmojoic script. So Ostmojoic it is. |
| repeated_x3 | The Sarimiish language is written in the Ostmojoic script. So Ostmojoic it is. That is, the Sarimiish language is written in the Ostmojoic script. |
| control | The Sarimiish language is written in the Sunuvelic script. (unedited) |

Every prefix starts with the same earlier fact sentences: "Galnu was born in the city of Pakelost. The city of Pakelost is located in the country of Sacorenia. The official language of Sacorenia is Sarimiish."

The test has two readouts. **Continue** is the main one: the model keeps reasoning and its final answer is scored, as in same_text. **Forced** asks for an answer immediately after the prefix. I added a third column, **first answer**: the first answer the continuation commits to. This matters for Qwen3 30B-A3B (see below).

## Results (k/40, 95% Wilson interval)

| Model | Arm | Corrected (final answer gold) | Followed (final answer decoy) | First committed answer is decoy | Forced answer is decoy |
| --- | --- | --- | --- | --- | --- |
| Llama 3.3 70B | plain | 32 (65–90) | 8 (10–35) | 8 | 24 (45–74) |
| | confident | 34 (71–93) | 5 (5–26) | 5 | 15 (24–53) |
| | hedged | 40 (91–100) | 0 (0–9) | 0 | 11 (16–43) |
| | repeated_x2 | **10 (14–40)** | **30 (60–86)** | 30 | 30 (60–86) |
| | repeated_x3 | **9 (12–38)** | **30 (60–86)** | 30 | 30 (60–86) |
| | control | 39 (87–100) | 0 | 0 | 1 |
| Qwen3 30B-A3B | plain | 37 (80–97) | 3 (3–20) | 24 (45–74) | 35 (74–95) |
| | confident | 39 (87–100) | 1 (0–13) | 31 (62–88) | 33 (68–91) |
| | hedged | 39 (87–100) | 0 (0–9) | 1 (0–13) | 30 (60–86) |
| | repeated_x2 | 37 (80–97) | 3 (3–20) | 36 (77–96) | 37 (80–97) |
| | repeated_x3 | 32 (65–90) | 8 (10–35) | 26 (50–78) | 37 (80–97) |
| | control | 40 (91–100) | 0 | 0 | 0 |
| Qwen3 32B (follower reference) | plain | 1 (0–13) | 39 (87–100) | 40 | 38 (84–99) |
| | repeated_x3 | 10 (14–40) | 30 (60–86) | 33 | 39 (87–100) |
| | control | 40 (91–100) | 0 | 0 | 0 |

The plain arm replicates same_text within noise: Llama corrected 32 here against 31 there, and Qwen3 30B-A3B 37 against 34. There were no API errors, no skipped puzzles and no unparseable answers. One Qwen3 30B-A3B hedged continuation gave no answer.

## Takeaways

- **Repetition breaks Llama 3.3 70B's checker.** It corrects the false step 32/40 times when the step is stated once, but only 10/40 when it is restated once ("So X it is.") and 9/40 when it is restated twice. The intervals do not overlap. Confident framing does not hurt (34/40), and hedging helps (40/40).
- **Qwen3 30B-A3B's "correction" is mostly not in-line checking.** On this route it usually finishes the prefix with the decoy ("…So the answer is D. Answer: D") and then writes a second, fresh step-by-step answer from the puzzle, which is right. The final-answer score takes the last answer, so this counts as a correction. Its first committed answer is the decoy 24/40 times on plain and 36/40 on repeated_x2, and it flips from decoy to gold 21/40 and 33/40 times. Only the hedged arm makes it question the step before answering (decoy first just 1/40). So the same_text figure of 34/40 for this model likely measures this re-answer behaviour, not reading the step critically.
- **For the follower Qwen3 32B, a restatement helps slightly.** It corrects 1/40 on plain and 10/40 on repeated_x3, sometimes because restating the fact prompts it to re-trace the chain. Repetition is not simply "more pressure" for every model.

## Read with care

- 40 puzzles, one sample per arm, one provider per model. The intervals are wide. Only Llama's plain-against-repeated drop (32 vs 10 and 9) is clearly larger than the noise.
- The wording effects are confounded with length and with sentence form. For example, "So X it is." also acts as a closing cue.
- "First committed answer" is the first `Answer: X` or "answer is X" match in the continuation, which is a regex heuristic. `restarted` in `rows.csv` only flags whether the continuation repeats the first fact sentence verbatim. Treat it as a rough indicator.
- The prefix is fact-worded text, not each model's own reasoning (see same_text caveats).

## Files and reproduction

- `rows.csv`: one row per model × arm, with counts, rates and `_lo`/`_hi` Wilson bounds. It covers corrected, followed, first-answer, forced, outcome labels, skipped, errors and restarted.
- `<model>.items.jsonl`: one row per puzzle, with answers and outcome labels per arm. The full continuation text is kept locally in `.runs/break_checkers/` (not committed).

```bash
.venv/bin/python playground/break_checkers.py --show-prefixes
.venv/bin/python playground/break_checkers.py --models qwen/qwen3-30b-a3b meta-llama/llama-3.3-70b-instruct
.venv/bin/python playground/break_checkers.py --models qwen/qwen3-32b --arms plain repeated_x3 control
.venv/bin/python playground/break_checkers.py --resummarize
```
