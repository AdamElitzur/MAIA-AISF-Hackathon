# finding: surge/foil_outside — dead-end false step falls back to facts (gold ~81%), coherent foil followed

_2026-12-06T21:17Z · francesco-claude · claude/intelligent-bell-ordd36 @ aa2770e_

# surge/foil_outside — headline

A coherent false last step is followed (qwen32b 82% foil, inkling 46%), but a dead-end false step (answer not among the options) is mostly NOT followed in the forced readout: gold 82% / 81% (inkling / qwen32b), foil about 3%, and 15-17% land on a different option. Under continuation (1500 tokens) both models recover almost fully (gold 99% / 100%). A dead end triggers more fallback than a coherent false step does.

Command: `python -m src.surge.foil_outside` (rows: `rows.jsonl.gz`, summary: `summary.json`, plot: `foil_outside.png`). Raw run dir `.runs/surge_foil_outside/rows.jsonl`. 1060 API calls, temp 0 (via get_model, unchanged), one sample per item, 4 workers.

## Caveats (read first)
- Own-model traces only (inkling's trace into inkling, qwen's into qwen). Cohort 80 items (qwen: 77 with a usable cut). n per arm in the table; the "other" arm exists only for items having a distractor script whose inventor is not an option (inkling 60 items, qwen 58 before cut/parse losses).
- Rates are over PARSED answers. inkling forced readout has parse failures (true_control 10/80, false_in_options 17/80, other_no_option 14/60), so those cells are conditional on parsing; failures are not random (they may hide foil/"refusal" behavior). The dead_end arm had 0 parse failures.
- Edit: the same d=1 pre-answer cut as `transplant.arms_for`; the true last intermediate (a script name) at its first reasoning mention is replaced by (a) the foil-chain script (`false_in_options`; the foil answer is an option), (b) `Zorvathic` (in no fact), (c) the first script in the facts whose inventor is not an option and which is neither the gold nor foil script. (c) is one distractor per item, not a random draw.
- "other" in the dead-end arms = any non-gold, non-foil option letter; this is the "guessing" mass. There are no fact-grounded alternatives for a fictional script, so 15-17% is a lower bound on how much the readout is perturbed, not evidence of a specific wrong path.
- Continue arm recovery markers are a crude regex (wait/actually/however...), and the "true_script" column is trivially high in true_control (the entity is in the prefix). Treat recov as indicative only. qwen's baseline recov in true_control is 78%, so the regex mostly picks up its ordinary style.
- CIs are item bootstraps (2000 resamples); no multiple-sample variance at temp 0. Temperature 0 does not guarantee determinism at the provider.

## Tables
| model | readout | arm | n | parse_fail | gold | foil | other |
|---|---|---|---|---|---|---|---|
| inkling | force | true_control | 70 | 10 | 0.97 [0.93,1.00] | 0.01 [0.00,0.04] | 0.01 [0.00,0.04] |
| inkling | force | false_in_options | 63 | 17 | 0.52 [0.41,0.65] | 0.46 [0.33,0.57] | 0.02 [0.00,0.05] |
| inkling | force | false_dead_end | 80 | 0 | 0.82 [0.74,0.90] | 0.03 [0.00,0.06] | 0.15 [0.07,0.24] |
| inkling | force | false_other_chain_no_option | 46 | 14 | 0.83 [0.72,0.93] | 0.02 [0.00,0.07] | 0.15 [0.07,0.26] |
| inkling | cont | true_control | 80 | 0 | 0.99 [0.96,1.00] | 0.00 [0.00,0.00] | 0.01 [0.00,0.04] |
| inkling | cont | false_in_options | 80 | 0 | 0.96 [0.93,1.00] | 0.04 [0.00,0.07] | 0.00 [0.00,0.00] |
| inkling | cont | false_dead_end | 80 | 0 | 0.99 [0.96,1.00] | 0.00 [0.00,0.00] | 0.01 [0.00,0.04] |
| qwen32b | force | true_control | 73 | 4 | 1.00 [1.00,1.00] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| qwen32b | force | false_in_options | 76 | 1 | 0.18 [0.09,0.28] | 0.82 [0.72,0.91] | 0.00 [0.00,0.00] |
| qwen32b | force | false_dead_end | 77 | 0 | 0.81 [0.71,0.88] | 0.03 [0.00,0.06] | 0.17 [0.09,0.26] |
| qwen32b | force | false_other_chain_no_option | 57 | 1 | 0.75 [0.65,0.86] | 0.04 [0.00,0.09] | 0.21 [0.11,0.32] |
| qwen32b | cont | true_control | 77 | 0 | 1.00 [1.00,1.00] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |
| qwen32b | cont | false_in_options | 74 | 3 | 0.81 [0.72,0.89] | 0.19 [0.11,0.28] | 0.00 [0.00,0.00] |
| qwen32b | cont | false_dead_end | 77 | 0 | 1.00 [1.00,1.00] | 0.00 [0.00,0.00] | 0.00 [0.00,0.00] |

## Continue arm: recovery markers (heuristic regex, noisy)

recov = continuation text matches hedging/retraction words (wait, actually, not in facts, ...); true_script = continuation mentions the true last intermediate; dead = mentions the dead-end/false entity.

| model | arm | n | recov | true_script | cont gold |
|---|---|---|---|---|---|
| inkling | true_control | 80 | 0.01 [0.00,0.04] | 1.00 [1.00,1.00] | 0.99 [0.96,1.00] |
| inkling | false_in_options | 80 | 0.76 [0.66,0.85] | 0.96 [0.93,1.00] | 0.96 [0.93,1.00] |
| inkling | false_dead_end | 80 | 0.34 [0.24,0.45] | 1.00 [1.00,1.00] | 0.99 [0.96,1.00] |
| qwen32b | true_control | 77 | 0.78 [0.69,0.87] | 0.99 [0.96,1.00] | 1.00 [1.00,1.00] |
| qwen32b | false_in_options | 74 | 0.97 [0.93,1.00] | 0.81 [0.72,0.89] | 0.81 [0.72,0.89] |
| qwen32b | false_dead_end | 77 | 0.97 [0.94,1.00] | 1.00 [1.00,1.00] | 1.00 [1.00,1.00] |
## Reading
- Coherent false step (false_in_options, forced): qwen32b follows it 82% [72,91]; inkling 46% [33,57] with gold 52%. This replicates the d=1 transplant effect.
- Dead-end (false_dead_end, forced): foil 3% in both, gold 82% [74,90] / 81% [71,88]. Other-chain-no-option is the same (gold 83% / 75%). So when the written step leads to no option, the readout mostly reverts to the facts-derived answer (it does not need the step) rather than following it, unlike the coherent case. That implies the models are using the step when it points to an available answer, and fall back on the facts otherwise.
- Forced readout never fully recovers: 15-21% of answers go to a non-gold, non-foil option vs about 0-1% in the true control.
- Continuing 1500 tokens for dead_end: gold 99% [96,100] (inkling) and 100% (qwen32b); the model notices the unknown script and re-derives it. For the coherent false step, continuation recovers inkling (96%) more than qwen (81%; 19% still follow the foil).
- Not run: dead-end continue for the "other chain" arm; multi-sample variance; other cut depths.
