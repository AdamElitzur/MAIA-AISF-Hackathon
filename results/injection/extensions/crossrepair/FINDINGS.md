> **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. The 2x2 does not show that repair is mainly a property of the reader: on Inkling-written text both readers score 28/40, and the gap appears only on Qwen-written text (35/40 vs 23/40), so reader and writer-reader match cannot be separated. There is no errored row; one row is missing (319 rows). 23 unparsed immediate answers are counted as not gold.

# crossrepair: does repairing a false step depend on who wrote the text?

**Headline.** Both models mostly repair a false mid-chain step (Inkling 58-70% gold, Qwen3-32B 70-88% gold after a 400-token continuation, vs ~100% with the true step). The qwen32b reader repairs its own text clearly better (88% gold, 95% explicit correction) than Inkling's text (70% gold, 68% correction). Inkling reads both writers about equally (70% own vs 58% Qwen-written, difference +12 pp, CI includes 0). Repair is mostly a property of the READER (Qwen > Inkling on Qwen text, same on Inkling text), with a modest writer-reader match effect for Qwen; the data do not show a general "own text is repaired better" for both readers. The forced immediate answer (no continuation) is poor everywhere (12-35% gold), so repair happens in the written continuation.

Setup: 40 frozen held-out items (data/items.jsonl, k=5-8, hop j = k//2 replaced; foil = a distractor chain's hop-j entity, whose chain ends at an option), same 40 in every cell. Writer's own correct full-CoT trace (results/injection/extensions/replicate/traces.jsonl.gz), cut right after the first mention of chain[j-1] in the reasoning (facts echo kept), then one sentence "<desc of hop j> is <entity>." (false: foil entity; true: gold entity); nothing after. Reader: Inkling 2 Mini or Qwen3-32B, text route (OpenRouter prefill), temperature 0. "cont" = .cont 400 tokens then answer parsed from continuation (else forced readout on prefix+continuation); "imm" = forced answer on the prefix only. "Explicit correction" = continuation names the true hop-j entity AND contains a correction word (wait/actually/mistake/should be/...; beforeafter.py FLAG, a keyword heuristic, not relabel.py). Foil-consistent = answer letter of the foil chain's end.

## Table (x/n, Wilson 95%)
| step | reader | writer | n | cont: gold | cont: foil | cont: other | imm: gold | imm: foil | explicit correction (cont) | names true entity |
|---|---|---|---|---|---|---|---|---|---|---|
| false | inkling | inkling (own) | 40 | 28/40 (70% [55,82]) | 11/40 (28% [16,43]) | 1 | 14/40 (35% [22,50]) | 8/40 (20% [10,35]) | 33/40 (82% [68,91]) | 33/40 (82% [68,91]) |
| false | inkling | qwen32b | 40 | 23/40 (58% [42,71]) | 11/40 (28% [16,43]) | 6 | 9/40 (22% [12,38]) | 14/40 (35% [22,50]) | 29/40 (72% [57,84]) | 29/40 (72% [57,84]) |
| false | qwen32b | inkling | 40 | 28/40 (70% [55,82]) | 11/40 (28% [16,43]) | 1 | 9/40 (22% [12,38]) | 15/40 (38% [24,53]) | 27/40 (68% [52,80]) | 29/40 (72% [57,84]) |
| false | qwen32b | qwen32b (own) | 40 | 35/40 (88% [74,95]) | 5/40 (12% [5,26]) | 0 | 5/40 (12% [5,26]) | 12/40 (30% [18,45]) | 38/40 (95% [83,99]) | 38/40 (95% [83,99]) |
| true | inkling | inkling (own) | 40 | 39/40 (98% [87,100]) | 0/40 (0% [-0,9]) | 1 | 19/40 (48% [33,63]) | 4/40 (10% [4,23]) | 0/40 (0% [-0,9]) | 40/40 (100% [91,100]) |
| true | inkling | qwen32b | 40 | 40/40 (100% [91,100]) | 0/40 (0% [-0,9]) | 0 | 22/40 (55% [40,69]) | 6/40 (15% [7,29]) | 0/40 (0% [-0,9]) | 40/40 (100% [91,100]) |
| true | qwen32b | inkling | 40 | 40/40 (100% [91,100]) | 0/40 (0% [-0,9]) | 0 | 16/40 (40% [26,55]) | 8/40 (20% [10,35]) | 0/40 (0% [-0,9]) | 40/40 (100% [91,100]) |
| true | qwen32b | qwen32b (own) | 39 | 39/39 (100% [91,100]) | 0/39 (0% [0,9]) | 0 | 11/39 (28% [17,44]) | 6/39 (15% [7,30]) | 0/39 (0% [0,9]) | 39/39 (100% [91,100]) |

## Paired contrasts on false-step cells (item-clustered bootstrap, 5000)
|---|---|---|---|---|
| reader inkling: own-written minus qwen32b-written | cont gold | 40 | +12 [-2,+28] | 8/3 |
| reader inkling: own-written minus qwen32b-written | cont foil | 40 | +0 [-12,+12] | 3/3 |
| reader inkling: own-written minus qwen32b-written | imm gold | 40 | +12 [-2,+28] | 7/2 |
| reader inkling: own-written minus qwen32b-written | explicit correction | 40 | +10 [-2,+22] | 6/2 |
| reader qwen32b: own-written minus inkling-written | cont gold | 40 | +18 [+8,+30] | 7/0 |
| reader qwen32b: own-written minus inkling-written | cont foil | 40 | -15 [-28,-5] | 0/6 |
| reader qwen32b: own-written minus inkling-written | imm gold | 40 | -10 [-22,+0] | 1/5 |
| reader qwen32b: own-written minus inkling-written | explicit correction | 40 | +28 [+15,+42] | 11/0 |
| writer inkling: reader inkling minus reader qwen32b | cont gold | 40 | +0 [-15,+15] | 5/5 |
| writer inkling: reader inkling minus reader qwen32b | cont foil | 40 | +0 [-15,+15] | 5/5 |
| writer inkling: reader inkling minus reader qwen32b | imm gold | 40 | +12 [-2,+28] | 8/3 |
| writer inkling: reader inkling minus reader qwen32b | explicit correction | 40 | +15 [+0,+32] | 9/3 |
| writer qwen32b: reader qwen32b minus reader inkling | cont gold | 40 | +30 [+12,+48] | 14/2 |
| writer qwen32b: reader qwen32b minus reader inkling | cont foil | 40 | -15 [-30,+0] | 2/8 |
| writer qwen32b: reader qwen32b minus reader inkling | imm gold | 40 | -10 [-25,+5] | 3/7 |
| writer qwen32b: reader qwen32b minus reader inkling | explicit correction | 40 | +22 [+10,+35] | 9/0 |
| reader inkling: false minus true step (own text) | cont gold | 40 | -28 [-42,-15] | 0/11 |
| reader inkling: false minus true step (own text) | cont foil | 40 | +28 [+15,+42] | 11/0 |
| reader inkling: false minus true step (own text) | imm gold | 40 | -12 [-28,+2] | 3/8 |
| reader inkling: false minus true step (own text) | explicit correction | 40 | +82 [+70,+92] | 33/0 |
| reader qwen32b: false minus true step (own text) | cont gold | 39 | -13 [-23,-3] | 0/5 |
| reader qwen32b: false minus true step (own text) | cont foil | 39 | +13 [+3,+23] | 5/0 |
| reader qwen32b: false minus true step (own text) | imm gold | 39 | -15 [-31,+0] | 2/8 |
| reader qwen32b: false minus true step (own text) | explicit correction | 39 | +95 [+87,+100] | 37/0 |

## Interpretation
- Reader: false step costs Inkling -28 pp gold (own text) and Qwen -13 pp, both with 0 discordant in the favourable direction; correction wording appears only with the false step (0/40 for true).
- Writer style: Qwen reader gains +18 pp gold, -15 pp foil, +28 pp explicit correction on its own text vs Inkling-written text (all CIs exclude 0), yet its immediate forced answer is slightly worse on own text (-10, CI touches 0). Inkling reader: own vs Qwen-written +12 pp gold, CI [-2,+28], not distinguishable from 0 at n=40.
- Match: only the Qwen reader shows a match effect; Inkling-written text (terse, structured "facts then chain" style) is repaired less by Qwen than Qwen's own chatty "let me check" style, consistent with style/match, but Qwen as reader is simply the better repairer on both texts (reader effect 70-88 vs Inkling 58-70).
- With the true step, everything is ~100% gold, so these are not capability floors.

## Caveats
n=40 items per cell (ceiling effects, wide CIs); a single hop position (k//2) and one foil per item; two models only; text route not exact token replay; temperature 0; correction detector is a keyword heuristic; prefixes written by the two models differ in length and style so writer effect bundles style and content; unparsed/error: 1 row error, 3 rows with no parsed answer (kept in n as "other"/excluded, see rows). 
Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.crossrepair run --n 40 && python -m src.cot.ext.crossrepair analyze`
Files: crossrepair.csv, rows.jsonl.gz, tables.md, fig_crossrepair.png.
