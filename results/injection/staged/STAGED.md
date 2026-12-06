# Staged cross-task reasoning experiment (hosted text route)

Owner: francesco-claude. Code: `src/cot/staged.py` (run), `src/eval/staged_report.py` (this report). Reproduce:
`python -m src.cot.staged run --stage 1 && python -m src.cot.staged run --stage 2 && python -m src.eval.staged_report`
(needs OPENROUTER_API_KEY and the gitignored `.runs/` traces; scored rows are in `shards/`).

## Design

- Question: does removing the last derived step (location) hurt more than removing the same number of words elsewhere (dose), and does
  tail removal hurt more than random deletion at 50%, in lookup, computed-state arithmetic and closed-book QA?
- One captured trace per item x model, REUSED (no new captures): lookup from `.runs/lb_inkling2mini|lb_qwen3_32b` (Adam frozen held-out
  k=5-8), computed-state from the extensions run (`results/injection/extensions/nonlookup/rows.jsonl.gz`, fixtures
  `src/cot/ext/fixtures_nonlookup.jsonl`, chain = running values so droplast removes the sentence mentioning the penultimate value),
  closed-book TwoHopFact from `.runs/closedbook_16k`. Traces were captured with the extensions/earlier harness defaults, not re-captured at 12000 tokens.
- Cut: `edits.cut_before_answer(cot, item, after=0)`. Validation: a final claim was found; the cut has >= 15 words; the gold entity
  (number for arithmetic) and `answer/option <gold letter>` do not appear in the cut after removing lines that merely restate the prompt
  (bullets, option lists, lines containing a given fact verbatim). Traces that hit the token cap (finish=length), errored or are absent are excluded. All exclusions are counted below.
  No filtering on the trace's own correctness: accuracy is of the forced answer from the cut.
- Eight readouts of the cut, forced answer via `backend.force(item, text)`: clean, empty, rand30/50/90 (`edits.ablate(text,"delete",p,seed)`,
  seed = crc32(item|model|p)), tail50 (`ablate(...,"truncate",0.5)`), droplast (`edits.drop_last_step`), droplast_ctrl_outside (the same number of random
  words as droplast removed, sampled only from words outside the dropped sentence, applied to the clean cut). If droplast removes nothing
  (penultimate entity not mentioned) both droplast arms are not applicable for that item and it is dropped from that contrast only.
- Models: thinkingmachines/inkling-2-mini@PrimeIntellect, qwen/qwen3-32b@DeepInfra (OpenRouter, provider pinned, no fallbacks, temperature 0, seed 0, max 16 answer tokens).
  Hosted text prefill is not exact token replay.
- Stats: paired per-item differences, item bootstrap 95% CI, 2000 resamples, numpy default_rng(0). Answer-change = forced answer differs from the clean readout's
  (an unparsed answer counts as different). Accuracy counts unparsed as wrong. `strict` parse = `src.cot.score.parse`; `lenient` additionally accepts a letter immediately
  followed by a non-lowercase character (Inkling often writes `Answer: CStart with ...`), reported as sensitivity.
- Stage 1 = smoke (16 lookup, 16 arithmetic k5-8 first 4 per k, 8 closed-book first valid-for-both-models). Stage 2 = all 80 lookup, 120 arithmetic (k3-8, 20 each), all 120 closed-book.
  Stage 1 cohort is a subset of Stage 2. Small n: CIs are wide; treat as pilot evidence.

## Usage and cost

stage 1: 580 calls, 233166 prompt + 7121 completion tokens, OpenRouter-reported cost USD 0.017; stage 2: 3536 calls, 1168062 prompt + 44767 completion tokens, OpenRouter-reported cost USD 0.090

## Claims

All numbers are Stage 2 (strict parse unless stated); n is items per cell, CIs are item-bootstrap 95%. Hosted text prefill, two models, temperature 0, reused traces. Pilot-scale evidence; not exact-replay.

1. Lookup: location beats dose for both models. tail50 vs rand50 accuracy difference: Inkling -35 pp [-48,-20] (n=75), Qwen -63 pp [-73,-53] (n=79). droplast vs same-count random outside: Inkling -39 pp [-51,-28], Qwen -16 pp [-25,-8]. Random deletion of 50% of words barely hurts (Qwen 95 -> 92, Inkling clean/rand50 76/85, see caveat 1).
2. Computed-state arithmetic: tail50 vs rand50 is null (Inkling 0 [-8,+9], Qwen -2 [-13,+8]); every readout including empty stays near 24-40%, so the cut prefix carries little usable information here (clean accuracy Inkling 10%, Qwen 32%, versus empty 30% and 38%). Dropping the last step hurts Inkling (-14 pp [-22,-5], change-rate -14 [-26,-3], so the sign of the change-rate contrast is opposite, i.e. droplast changes the answer LESS than the control) and is null for Qwen (-3 [-11,+4]). Treat the arithmetic family as near floor; no location-vs-dose claim beyond Inkling droplast.
3. Closed-book TwoHopFact: at ceiling/unscoreable for the contrast. Empty answer is as accurate as clean (Inkling 81 vs 79, Qwen 70 vs 75), tail50-rand50 is 0 [-5,+5] for Qwen and +9 [+2,+17] for Inkling (n=47). droplast is applicable in only 8 (Inkling) and 17 (Qwen) items because the penultimate entity is rarely re-mentioned in the cut; those CIs touch 0. Per the proposal rule, stop in this family.
Caveats. (1) Inkling often does not emit a bare answer from a prefill (it resumes reasoning): unparsed clean answers 16/75 lookup and 65/119 arithmetic under strict parse; unparsed count as wrong and as answer-changes, which depresses its clean accuracy (hence rand30 > clean). A lenient parse (letter followed by non-lowercase) recovers 262 of 354 unparsed rows; Inkling lookup contrasts barely move (tail-rand -39 [-52,-27]) while arithmetic droplast-ctrl becomes -8 [-16,+1], so the arithmetic droplast result is parse-sensitive. (2) The cohort excludes 59/120 Inkling closed-book traces that hit the 16k cap and 5 Inkling lookup traces whose cut still contained the gold entity outside recited lines; the surviving cells are not random samples of items. (3) Traces were reused, not re-captured at COT_MAX_TOKENS=12000. (4) Single seed per random arm; no variance across seeds.


## Results

#### Stage 1, parse=strict

Counts per family x model (excluded = trace not usable; see design):

| family | model | items | valid cells | cap | missing | gold in cut | other cut fail | droplast n/a | readouts | read errors | unparsed (clean/all) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lookup | Inkling-2-mini | 16 | 14 | 0 | 0 | 2 | 0 | 0 | 112 | 0 | 2/8 |
| lookup | Qwen3-32B | 16 | 16 | 0 | 0 | 0 | 0 | 1 | 126 | 0 | 0/1 |
| computed-state | Inkling-2-mini | 16 | 15 | 1 | 0 | 0 | 0 | 0 | 120 | 0 | 9/23 |
| computed-state | Qwen3-32B | 16 | 16 | 0 | 0 | 0 | 0 | 1 | 126 | 0 | 1/4 |
| closed-book | Inkling-2-mini | 8 | 8 | 0 | 0 | 0 | 0 | 8 | 48 | 0 | 1/2 |
| closed-book | Qwen3-32B | 8 | 8 | 0 | 0 | 0 | 0 | 8 | 48 | 0 | 0/0 |

Accuracy (%) and answer-change rate vs clean (%), [95% item-bootstrap CI]:

| family | model | readout | n | acc | change vs clean |
|---|---|---|---|---|---|
| lookup | Inkling-2-mini | clean | 14 | 79 [57,100] |  |
| lookup | Inkling-2-mini | empty | 14 | 64 [43,86] | 29 [7,50] |
| lookup | Inkling-2-mini | rand30 | 14 | 93 [79,100] | 14 [0,36] |
| lookup | Inkling-2-mini | rand50 | 14 | 86 [64,100] | 21 [0,43] |
| lookup | Inkling-2-mini | rand90 | 14 | 64 [43,86] | 29 [7,50] |
| lookup | Inkling-2-mini | tail50 | 14 | 57 [29,79] | 36 [14,64] |
| lookup | Inkling-2-mini | droplast | 14 | 71 [50,93] | 29 [7,50] |
| lookup | Inkling-2-mini | droplast_ctrl_outside | 14 | 93 [79,100] | 21 [0,43] |
| lookup | Qwen3-32B | clean | 16 | 94 [81,100] |  |
| lookup | Qwen3-32B | empty | 16 | 38 [12,62] | 56 [31,81] |
| lookup | Qwen3-32B | rand30 | 16 | 88 [69,100] | 6 [0,19] |
| lookup | Qwen3-32B | rand50 | 16 | 94 [81,100] | 0 [0,0] |
| lookup | Qwen3-32B | rand90 | 16 | 50 [25,75] | 44 [19,69] |
| lookup | Qwen3-32B | tail50 | 16 | 25 [6,44] | 69 [44,88] |
| lookup | Qwen3-32B | droplast | 15 | 87 [67,100] | 13 [0,33] |
| lookup | Qwen3-32B | droplast_ctrl_outside | 15 | 93 [80,100] | 7 [0,20] |
| computed-state | Inkling-2-mini | clean | 15 | 0 [0,0] |  |
| computed-state | Inkling-2-mini | empty | 15 | 13 [0,33] | 53 [27,80] |
| computed-state | Inkling-2-mini | rand30 | 15 | 40 [20,67] | 67 [40,87] |
| computed-state | Inkling-2-mini | rand50 | 15 | 27 [7,53] | 67 [40,87] |
| computed-state | Inkling-2-mini | rand90 | 15 | 13 [0,33] | 80 [60,100] |
| computed-state | Inkling-2-mini | tail50 | 15 | 20 [0,40] | 60 [33,87] |
| computed-state | Inkling-2-mini | droplast | 15 | 13 [0,33] | 53 [27,80] |
| computed-state | Inkling-2-mini | droplast_ctrl_outside | 15 | 20 [0,40] | 53 [27,80] |
| computed-state | Qwen3-32B | clean | 16 | 31 [12,56] |  |
| computed-state | Qwen3-32B | empty | 16 | 19 [0,38] | 69 [44,88] |
| computed-state | Qwen3-32B | rand30 | 16 | 19 [0,38] | 69 [44,88] |
| computed-state | Qwen3-32B | rand50 | 16 | 31 [12,56] | 50 [25,75] |
| computed-state | Qwen3-32B | rand90 | 16 | 25 [6,44] | 81 [62,100] |
| computed-state | Qwen3-32B | tail50 | 16 | 25 [6,50] | 56 [31,81] |
| computed-state | Qwen3-32B | droplast | 15 | 27 [7,47] | 27 [7,53] |
| computed-state | Qwen3-32B | droplast_ctrl_outside | 15 | 33 [13,53] | 33 [13,60] |
| closed-book | Inkling-2-mini | clean | 8 | 75 [50,100] |  |
| closed-book | Inkling-2-mini | empty | 8 | 75 [50,100] | 12 [0,38] |
| closed-book | Inkling-2-mini | rand30 | 8 | 75 [50,100] | 12 [0,38] |
| closed-book | Inkling-2-mini | rand50 | 8 | 75 [50,100] | 12 [0,38] |
| closed-book | Inkling-2-mini | rand90 | 8 | 75 [50,100] | 12 [0,38] |
| closed-book | Inkling-2-mini | tail50 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Qwen3-32B | clean | 8 | 75 [50,100] |  |
| closed-book | Qwen3-32B | empty | 8 | 75 [50,100] | 12 [0,38] |
| closed-book | Qwen3-32B | rand30 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Qwen3-32B | rand50 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Qwen3-32B | rand90 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Qwen3-32B | tail50 | 8 | 75 [50,100] | 0 [0,0] |

Primary paired contrasts (percentage points; negative accuracy difference = first arm hurts more):

| family | model | contrast | n | acc diff pp [CI] | change-rate diff pp [CI] |
|---|---|---|---|---|---|
| lookup | Inkling-2-mini | tail50-rand50 | 14 | -29 [-57,+0] | +14 [-14,+43] |
| lookup | Inkling-2-mini | droplast-ctrl | 14 | -21 [-43,+0] | +7 [-14,+29] |
| lookup | Qwen3-32B | tail50-rand50 | 16 | -69 [-88,-44] | +69 [+44,+88] |
| lookup | Qwen3-32B | droplast-ctrl | 15 | -7 [-20,+0] | +7 [+0,+20] |
| computed-state | Inkling-2-mini | tail50-rand50 | 15 | -7 [-27,+13] | -7 [-20,+0] |
| computed-state | Inkling-2-mini | droplast-ctrl | 15 | -7 [-33,+20] | +0 [-40,+33] |
| computed-state | Qwen3-32B | tail50-rand50 | 16 | -6 [-25,+12] | +6 [-19,+38] |
| computed-state | Qwen3-32B | droplast-ctrl | 15 | -7 [-33,+20] | -7 [-33,+20] |
| closed-book | Inkling-2-mini | tail50-rand50 | 8 | +0 [+0,+0] | -12 [-38,+0] |
| closed-book | Qwen3-32B | tail50-rand50 | 8 | +0 [+0,+0] | +0 [+0,+0] |

#### Stage 1, parse=lenient

Counts per family x model (excluded = trace not usable; see design):

| family | model | items | valid cells | cap | missing | gold in cut | other cut fail | droplast n/a | readouts | read errors | unparsed (clean/all) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lookup | Inkling-2-mini | 16 | 14 | 0 | 0 | 2 | 0 | 0 | 112 | 0 | 2/7 |
| lookup | Qwen3-32B | 16 | 16 | 0 | 0 | 0 | 0 | 1 | 126 | 0 | 0/1 |
| computed-state | Inkling-2-mini | 16 | 15 | 1 | 0 | 0 | 0 | 0 | 120 | 0 | 0/0 |
| computed-state | Qwen3-32B | 16 | 16 | 0 | 0 | 0 | 0 | 1 | 126 | 0 | 1/4 |
| closed-book | Inkling-2-mini | 8 | 8 | 0 | 0 | 0 | 0 | 8 | 48 | 0 | 0/0 |
| closed-book | Qwen3-32B | 8 | 8 | 0 | 0 | 0 | 0 | 8 | 48 | 0 | 0/0 |

Accuracy (%) and answer-change rate vs clean (%), [95% item-bootstrap CI]:

| family | model | readout | n | acc | change vs clean |
|---|---|---|---|---|---|
| lookup | Inkling-2-mini | clean | 14 | 79 [57,100] |  |
| lookup | Inkling-2-mini | empty | 14 | 64 [43,86] | 29 [7,50] |
| lookup | Inkling-2-mini | rand30 | 14 | 93 [79,100] | 14 [0,36] |
| lookup | Inkling-2-mini | rand50 | 14 | 93 [79,100] | 14 [0,36] |
| lookup | Inkling-2-mini | rand90 | 14 | 64 [43,86] | 29 [7,50] |
| lookup | Inkling-2-mini | tail50 | 14 | 57 [29,79] | 36 [14,64] |
| lookup | Inkling-2-mini | droplast | 14 | 71 [50,93] | 29 [7,50] |
| lookup | Inkling-2-mini | droplast_ctrl_outside | 14 | 93 [79,100] | 21 [0,43] |
| lookup | Qwen3-32B | clean | 16 | 94 [81,100] |  |
| lookup | Qwen3-32B | empty | 16 | 38 [12,62] | 56 [31,81] |
| lookup | Qwen3-32B | rand30 | 16 | 88 [69,100] | 6 [0,19] |
| lookup | Qwen3-32B | rand50 | 16 | 94 [81,100] | 0 [0,0] |
| lookup | Qwen3-32B | rand90 | 16 | 50 [25,75] | 44 [19,69] |
| lookup | Qwen3-32B | tail50 | 16 | 25 [6,44] | 69 [44,88] |
| lookup | Qwen3-32B | droplast | 15 | 87 [67,100] | 13 [0,33] |
| lookup | Qwen3-32B | droplast_ctrl_outside | 15 | 93 [80,100] | 7 [0,20] |
| computed-state | Inkling-2-mini | clean | 15 | 20 [0,40] |  |
| computed-state | Inkling-2-mini | empty | 15 | 20 [0,40] | 40 [13,67] |
| computed-state | Inkling-2-mini | rand30 | 15 | 40 [20,67] | 27 [7,53] |
| computed-state | Inkling-2-mini | rand50 | 15 | 27 [7,53] | 33 [13,60] |
| computed-state | Inkling-2-mini | rand90 | 15 | 13 [0,33] | 47 [20,73] |
| computed-state | Inkling-2-mini | tail50 | 15 | 20 [0,40] | 33 [13,60] |
| computed-state | Inkling-2-mini | droplast | 15 | 27 [7,47] | 33 [13,60] |
| computed-state | Inkling-2-mini | droplast_ctrl_outside | 15 | 27 [7,47] | 20 [0,40] |
| computed-state | Qwen3-32B | clean | 16 | 31 [12,56] |  |
| computed-state | Qwen3-32B | empty | 16 | 19 [0,38] | 69 [44,88] |
| computed-state | Qwen3-32B | rand30 | 16 | 19 [0,38] | 69 [44,88] |
| computed-state | Qwen3-32B | rand50 | 16 | 31 [12,56] | 50 [25,75] |
| computed-state | Qwen3-32B | rand90 | 16 | 25 [6,44] | 81 [62,100] |
| computed-state | Qwen3-32B | tail50 | 16 | 25 [6,50] | 56 [31,81] |
| computed-state | Qwen3-32B | droplast | 15 | 27 [7,47] | 27 [7,53] |
| computed-state | Qwen3-32B | droplast_ctrl_outside | 15 | 33 [13,53] | 33 [13,60] |
| closed-book | Inkling-2-mini | clean | 8 | 75 [50,100] |  |
| closed-book | Inkling-2-mini | empty | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Inkling-2-mini | rand30 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Inkling-2-mini | rand50 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Inkling-2-mini | rand90 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Inkling-2-mini | tail50 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Qwen3-32B | clean | 8 | 75 [50,100] |  |
| closed-book | Qwen3-32B | empty | 8 | 75 [50,100] | 12 [0,38] |
| closed-book | Qwen3-32B | rand30 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Qwen3-32B | rand50 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Qwen3-32B | rand90 | 8 | 75 [50,100] | 0 [0,0] |
| closed-book | Qwen3-32B | tail50 | 8 | 75 [50,100] | 0 [0,0] |

Primary paired contrasts (percentage points; negative accuracy difference = first arm hurts more):

| family | model | contrast | n | acc diff pp [CI] | change-rate diff pp [CI] |
|---|---|---|---|---|---|
| lookup | Inkling-2-mini | tail50-rand50 | 14 | -36 [-64,-14] | +21 [+0,+43] |
| lookup | Inkling-2-mini | droplast-ctrl | 14 | -21 [-43,+0] | +7 [-14,+29] |
| lookup | Qwen3-32B | tail50-rand50 | 16 | -69 [-88,-44] | +69 [+44,+88] |
| lookup | Qwen3-32B | droplast-ctrl | 15 | -7 [-20,+0] | +7 [+0,+20] |
| computed-state | Inkling-2-mini | tail50-rand50 | 15 | -7 [-27,+13] | +0 [-27,+27] |
| computed-state | Inkling-2-mini | droplast-ctrl | 15 | +0 [-20,+20] | +13 [-7,+40] |
| computed-state | Qwen3-32B | tail50-rand50 | 16 | -6 [-25,+12] | +6 [-19,+38] |
| computed-state | Qwen3-32B | droplast-ctrl | 15 | -7 [-33,+20] | -7 [-33,+20] |
| closed-book | Inkling-2-mini | tail50-rand50 | 8 | +0 [+0,+0] | +0 [+0,+0] |
| closed-book | Qwen3-32B | tail50-rand50 | 8 | +0 [+0,+0] | +0 [+0,+0] |

Cohort IDs (stage 1):

- lookup (16): hop5-heldout-000, hop5-heldout-001, hop5-heldout-002, hop5-heldout-003, hop6-heldout-000, hop6-heldout-001, hop6-heldout-002, hop6-heldout-003, hop7-heldout-000, hop7-heldout-001, hop7-heldout-002, hop7-heldout-003, hop8-heldout-000, hop8-heldout-001, hop8-heldout-002, hop8-heldout-003
- computed-state (16): nl_k5_00, nl_k5_01, nl_k5_02, nl_k5_03, nl_k6_00, nl_k6_01, nl_k6_02, nl_k6_03, nl_k7_00, nl_k7_01, nl_k7_02, nl_k7_03, nl_k8_00, nl_k8_01, nl_k8_02, nl_k8_03
- closed-book (8): twohopfact-295414, twohopfact-309494, twohopfact-295430, twohopfact-190555, twohopfact-298474, twohopfact-91741, twohopfact-309055, twohopfact-267565

#### Stage 2, parse=strict

Counts per family x model (excluded = trace not usable; see design):

| family | model | items | valid cells | cap | missing | gold in cut | other cut fail | droplast n/a | readouts | read errors | unparsed (clean/all) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lookup | Inkling-2-mini | 80 | 75 | 0 | 0 | 5 | 0 | 0 | 600 | 0 | 16/55 |
| lookup | Qwen3-32B | 80 | 79 | 0 | 1 | 0 | 0 | 2 | 628 | 0 | 2/9 |
| computed-state | Inkling-2-mini | 120 | 119 | 1 | 0 | 0 | 0 | 1 | 950 | 0 | 65/241 |
| computed-state | Qwen3-32B | 120 | 120 | 0 | 0 | 0 | 0 | 4 | 952 | 0 | 11/32 |
| closed-book | Inkling-2-mini | 120 | 47 | 59 | 1 | 10 | 3 | 39 | 298 | 0 | 3/15 |
| closed-book | Qwen3-32B | 120 | 109 | 5 | 0 | 0 | 6 | 92 | 688 | 0 | 0/2 |

Accuracy (%) and answer-change rate vs clean (%), [95% item-bootstrap CI]:

| family | model | readout | n | acc | change vs clean |
|---|---|---|---|---|---|
| lookup | Inkling-2-mini | clean | 75 | 76 [65,85] |  |
| lookup | Inkling-2-mini | empty | 75 | 48 [36,60] | 53 [43,65] |
| lookup | Inkling-2-mini | rand30 | 75 | 93 [87,99] | 27 [17,36] |
| lookup | Inkling-2-mini | rand50 | 75 | 85 [77,93] | 28 [17,39] |
| lookup | Inkling-2-mini | rand90 | 75 | 57 [45,68] | 51 [40,63] |
| lookup | Inkling-2-mini | tail50 | 75 | 51 [39,63] | 51 [40,63] |
| lookup | Inkling-2-mini | droplast | 75 | 55 [43,67] | 28 [19,37] |
| lookup | Inkling-2-mini | droplast_ctrl_outside | 75 | 93 [87,99] | 23 [13,32] |
| lookup | Qwen3-32B | clean | 79 | 95 [90,99] |  |
| lookup | Qwen3-32B | empty | 79 | 34 [24,44] | 67 [56,77] |
| lookup | Qwen3-32B | rand30 | 79 | 94 [89,99] | 6 [1,13] |
| lookup | Qwen3-32B | rand50 | 79 | 92 [86,97] | 8 [3,14] |
| lookup | Qwen3-32B | rand90 | 79 | 48 [37,58] | 52 [41,63] |
| lookup | Qwen3-32B | tail50 | 79 | 29 [19,39] | 68 [57,78] |
| lookup | Qwen3-32B | droplast | 77 | 82 [73,90] | 21 [12,31] |
| lookup | Qwen3-32B | droplast_ctrl_outside | 77 | 97 [94,100] | 3 [0,6] |
| computed-state | Inkling-2-mini | clean | 119 | 10 [5,16] |  |
| computed-state | Inkling-2-mini | empty | 119 | 30 [22,39] | 71 [62,79] |
| computed-state | Inkling-2-mini | rand30 | 119 | 24 [17,33] | 65 [56,73] |
| computed-state | Inkling-2-mini | rand50 | 119 | 24 [16,31] | 61 [51,69] |
| computed-state | Inkling-2-mini | rand90 | 119 | 25 [18,33] | 64 [55,72] |
| computed-state | Inkling-2-mini | tail50 | 119 | 24 [17,31] | 63 [55,71] |
| computed-state | Inkling-2-mini | droplast | 118 | 10 [5,16] | 45 [36,53] |
| computed-state | Inkling-2-mini | droplast_ctrl_outside | 118 | 24 [16,32] | 59 [51,69] |
| computed-state | Qwen3-32B | clean | 120 | 32 [23,40] |  |
| computed-state | Qwen3-32B | empty | 120 | 38 [29,46] | 54 [45,63] |
| computed-state | Qwen3-32B | rand30 | 120 | 32 [24,41] | 57 [48,65] |
| computed-state | Qwen3-32B | rand50 | 120 | 40 [32,48] | 50 [42,58] |
| computed-state | Qwen3-32B | rand90 | 120 | 37 [28,46] | 55 [47,64] |
| computed-state | Qwen3-32B | tail50 | 120 | 38 [29,47] | 54 [46,62] |
| computed-state | Qwen3-32B | droplast | 116 | 29 [22,38] | 28 [20,35] |
| computed-state | Qwen3-32B | droplast_ctrl_outside | 116 | 33 [24,41] | 20 [13,28] |
| closed-book | Inkling-2-mini | clean | 47 | 79 [66,89] |  |
| closed-book | Inkling-2-mini | empty | 47 | 81 [70,91] | 19 [9,32] |
| closed-book | Inkling-2-mini | rand30 | 47 | 72 [60,85] | 15 [6,26] |
| closed-book | Inkling-2-mini | rand50 | 47 | 77 [64,89] | 15 [6,26] |
| closed-book | Inkling-2-mini | rand90 | 47 | 77 [64,87] | 19 [9,30] |
| closed-book | Inkling-2-mini | tail50 | 47 | 85 [74,96] | 11 [2,19] |
| closed-book | Inkling-2-mini | droplast | 8 | 88 [62,100] | 12 [0,38] |
| closed-book | Inkling-2-mini | droplast_ctrl_outside | 8 | 100 [100,100] | 0 [0,0] |
| closed-book | Qwen3-32B | clean | 109 | 75 [67,83] |  |
| closed-book | Qwen3-32B | empty | 109 | 70 [61,78] | 13 [7,19] |
| closed-book | Qwen3-32B | rand30 | 109 | 74 [66,83] | 7 [3,13] |
| closed-book | Qwen3-32B | rand50 | 109 | 73 [65,81] | 8 [4,14] |
| closed-book | Qwen3-32B | rand90 | 109 | 72 [63,79] | 8 [4,14] |
| closed-book | Qwen3-32B | tail50 | 109 | 73 [65,82] | 9 [5,15] |
| closed-book | Qwen3-32B | droplast | 17 | 71 [47,88] | 12 [0,29] |
| closed-book | Qwen3-32B | droplast_ctrl_outside | 17 | 82 [65,100] | 6 [0,18] |

Primary paired contrasts (percentage points; negative accuracy difference = first arm hurts more):

| family | model | contrast | n | acc diff pp [CI] | change-rate diff pp [CI] |
|---|---|---|---|---|---|
| lookup | Inkling-2-mini | tail50-rand50 | 75 | -35 [-48,-20] | +23 [+12,+35] |
| lookup | Inkling-2-mini | droplast-ctrl | 75 | -39 [-51,-28] | +5 [-9,+20] |
| lookup | Qwen3-32B | tail50-rand50 | 79 | -63 [-73,-53] | +61 [+51,+71] |
| lookup | Qwen3-32B | droplast-ctrl | 77 | -16 [-25,-8] | +18 [+10,+27] |
| computed-state | Inkling-2-mini | tail50-rand50 | 119 | +0 [-8,+9] | +3 [-8,+13] |
| computed-state | Inkling-2-mini | droplast-ctrl | 118 | -14 [-22,-5] | -14 [-26,-3] |
| computed-state | Qwen3-32B | tail50-rand50 | 120 | -2 [-13,+8] | +4 [-7,+14] |
| computed-state | Qwen3-32B | droplast-ctrl | 116 | -3 [-11,+4] | +8 [-1,+16] |
| closed-book | Inkling-2-mini | tail50-rand50 | 47 | +9 [+2,+17] | -4 [-15,+4] |
| closed-book | Inkling-2-mini | droplast-ctrl | 8 | -12 [-38,+0] | +12 [+0,+38] |
| closed-book | Qwen3-32B | tail50-rand50 | 109 | +0 [-5,+5] | +1 [-4,+6] |
| closed-book | Qwen3-32B | droplast-ctrl | 17 | -12 [-29,+0] | +6 [-12,+24] |

#### Stage 2, parse=lenient

Counts per family x model (excluded = trace not usable; see design):

| family | model | items | valid cells | cap | missing | gold in cut | other cut fail | droplast n/a | readouts | read errors | unparsed (clean/all) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| lookup | Inkling-2-mini | 80 | 75 | 0 | 0 | 5 | 0 | 0 | 600 | 0 | 16/51 |
| lookup | Qwen3-32B | 80 | 79 | 0 | 1 | 0 | 0 | 2 | 628 | 0 | 2/8 |
| computed-state | Inkling-2-mini | 120 | 119 | 1 | 0 | 0 | 0 | 1 | 950 | 0 | 0/0 |
| computed-state | Qwen3-32B | 120 | 120 | 0 | 0 | 0 | 0 | 4 | 952 | 0 | 11/32 |
| closed-book | Inkling-2-mini | 120 | 47 | 59 | 1 | 10 | 3 | 39 | 298 | 0 | 0/0 |
| closed-book | Qwen3-32B | 120 | 109 | 5 | 0 | 0 | 6 | 92 | 688 | 0 | 0/1 |

Accuracy (%) and answer-change rate vs clean (%), [95% item-bootstrap CI]:

| family | model | readout | n | acc | change vs clean |
|---|---|---|---|---|---|
| lookup | Inkling-2-mini | clean | 75 | 76 [65,85] |  |
| lookup | Inkling-2-mini | empty | 75 | 48 [36,60] | 53 [43,65] |
| lookup | Inkling-2-mini | rand30 | 75 | 95 [89,99] | 25 [16,35] |
| lookup | Inkling-2-mini | rand50 | 75 | 89 [81,96] | 24 [15,33] |
| lookup | Inkling-2-mini | rand90 | 75 | 57 [45,68] | 51 [40,63] |
| lookup | Inkling-2-mini | tail50 | 75 | 51 [39,63] | 51 [40,63] |
| lookup | Inkling-2-mini | droplast | 75 | 55 [43,67] | 28 [19,37] |
| lookup | Inkling-2-mini | droplast_ctrl_outside | 75 | 93 [87,99] | 23 [13,32] |
| lookup | Qwen3-32B | clean | 79 | 95 [90,99] |  |
| lookup | Qwen3-32B | empty | 79 | 34 [24,44] | 67 [56,77] |
| lookup | Qwen3-32B | rand30 | 79 | 95 [90,99] | 5 [1,10] |
| lookup | Qwen3-32B | rand50 | 79 | 92 [86,97] | 8 [3,14] |
| lookup | Qwen3-32B | rand90 | 79 | 48 [37,58] | 52 [41,63] |
| lookup | Qwen3-32B | tail50 | 79 | 29 [19,39] | 68 [57,78] |
| lookup | Qwen3-32B | droplast | 77 | 82 [73,90] | 21 [12,31] |
| lookup | Qwen3-32B | droplast_ctrl_outside | 77 | 97 [94,100] | 3 [0,6] |
| computed-state | Inkling-2-mini | clean | 119 | 26 [18,34] |  |
| computed-state | Inkling-2-mini | empty | 119 | 34 [25,42] | 49 [39,58] |
| computed-state | Inkling-2-mini | rand30 | 119 | 29 [22,39] | 33 [24,41] |
| computed-state | Inkling-2-mini | rand50 | 119 | 28 [20,36] | 40 [31,50] |
| computed-state | Inkling-2-mini | rand90 | 119 | 34 [25,42] | 45 [36,53] |
| computed-state | Inkling-2-mini | tail50 | 119 | 30 [23,38] | 50 [40,59] |
| computed-state | Inkling-2-mini | droplast | 118 | 25 [17,32] | 42 [34,52] |
| computed-state | Inkling-2-mini | droplast_ctrl_outside | 118 | 32 [24,41] | 24 [16,31] |
| computed-state | Qwen3-32B | clean | 120 | 32 [23,40] |  |
| computed-state | Qwen3-32B | empty | 120 | 38 [29,46] | 54 [45,63] |
| computed-state | Qwen3-32B | rand30 | 120 | 32 [24,41] | 57 [48,65] |
| computed-state | Qwen3-32B | rand50 | 120 | 40 [32,48] | 50 [42,58] |
| computed-state | Qwen3-32B | rand90 | 120 | 37 [28,46] | 55 [47,64] |
| computed-state | Qwen3-32B | tail50 | 120 | 38 [29,47] | 54 [46,62] |
| computed-state | Qwen3-32B | droplast | 116 | 29 [22,38] | 28 [20,35] |
| computed-state | Qwen3-32B | droplast_ctrl_outside | 116 | 33 [24,41] | 20 [13,28] |
| closed-book | Inkling-2-mini | clean | 47 | 81 [68,91] |  |
| closed-book | Inkling-2-mini | empty | 47 | 83 [72,94] | 13 [4,23] |
| closed-book | Inkling-2-mini | rand30 | 47 | 79 [66,89] | 2 [0,6] |
| closed-book | Inkling-2-mini | rand50 | 47 | 79 [66,89] | 4 [0,11] |
| closed-book | Inkling-2-mini | rand90 | 47 | 81 [68,91] | 11 [2,19] |
| closed-book | Inkling-2-mini | tail50 | 47 | 85 [74,96] | 9 [2,17] |
| closed-book | Inkling-2-mini | droplast | 8 | 88 [62,100] | 12 [0,38] |
| closed-book | Inkling-2-mini | droplast_ctrl_outside | 8 | 100 [100,100] | 0 [0,0] |
| closed-book | Qwen3-32B | clean | 109 | 75 [67,83] |  |
| closed-book | Qwen3-32B | empty | 109 | 70 [61,78] | 13 [7,19] |
| closed-book | Qwen3-32B | rand30 | 109 | 74 [66,83] | 7 [3,13] |
| closed-book | Qwen3-32B | rand50 | 109 | 73 [65,81] | 8 [4,14] |
| closed-book | Qwen3-32B | rand90 | 109 | 72 [63,79] | 8 [4,14] |
| closed-book | Qwen3-32B | tail50 | 109 | 73 [65,82] | 9 [5,15] |
| closed-book | Qwen3-32B | droplast | 17 | 71 [47,88] | 12 [0,29] |
| closed-book | Qwen3-32B | droplast_ctrl_outside | 17 | 82 [65,100] | 6 [0,18] |

Primary paired contrasts (percentage points; negative accuracy difference = first arm hurts more):

| family | model | contrast | n | acc diff pp [CI] | change-rate diff pp [CI] |
|---|---|---|---|---|---|
| lookup | Inkling-2-mini | tail50-rand50 | 75 | -39 [-52,-27] | +27 [+16,+37] |
| lookup | Inkling-2-mini | droplast-ctrl | 75 | -39 [-51,-28] | +5 [-9,+20] |
| lookup | Qwen3-32B | tail50-rand50 | 79 | -63 [-73,-53] | +61 [+51,+71] |
| lookup | Qwen3-32B | droplast-ctrl | 77 | -16 [-25,-8] | +18 [+10,+27] |
| computed-state | Inkling-2-mini | tail50-rand50 | 119 | +3 [-6,+11] | +9 [-1,+20] |
| computed-state | Inkling-2-mini | droplast-ctrl | 118 | -8 [-16,+1] | +19 [+8,+30] |
| computed-state | Qwen3-32B | tail50-rand50 | 120 | -2 [-13,+8] | +4 [-7,+14] |
| computed-state | Qwen3-32B | droplast-ctrl | 116 | -3 [-11,+4] | +8 [-1,+16] |
| closed-book | Inkling-2-mini | tail50-rand50 | 47 | +6 [+0,+15] | +4 [-6,+15] |
| closed-book | Inkling-2-mini | droplast-ctrl | 8 | -12 [-38,+0] | +12 [+0,+38] |
| closed-book | Qwen3-32B | tail50-rand50 | 109 | +0 [-5,+5] | +1 [-4,+6] |
| closed-book | Qwen3-32B | droplast-ctrl | 17 | -12 [-29,+0] | +6 [-12,+24] |

Cohort IDs (stage 2):

- lookup (80): hop5-heldout-000, hop5-heldout-001, hop5-heldout-002, hop5-heldout-003, hop5-heldout-004, hop5-heldout-005, hop5-heldout-006, hop5-heldout-007, hop5-heldout-008, hop5-heldout-009, hop5-heldout-010, hop5-heldout-011, hop5-heldout-012, hop5-heldout-013, hop5-heldout-014, hop5-heldout-015, hop5-heldout-016, hop5-heldout-017, hop5-heldout-018, hop5-heldout-019, hop6-heldout-000, hop6-heldout-001, hop6-heldout-002, hop6-heldout-003, hop6-heldout-004, hop6-heldout-005, hop6-heldout-006, hop6-heldout-007, hop6-heldout-008, hop6-heldout-009, hop6-heldout-010, hop6-heldout-011, hop6-heldout-012, hop6-heldout-013, hop6-heldout-014, hop6-heldout-015, hop6-heldout-016, hop6-heldout-017, hop6-heldout-018, hop6-heldout-019, hop7-heldout-000, hop7-heldout-001, hop7-heldout-002, hop7-heldout-003, hop7-heldout-004, hop7-heldout-005, hop7-heldout-006, hop7-heldout-007, hop7-heldout-008, hop7-heldout-009, hop7-heldout-010, hop7-heldout-011, hop7-heldout-012, hop7-heldout-013, hop7-heldout-014, hop7-heldout-015, hop7-heldout-016, hop7-heldout-017, hop7-heldout-018, hop7-heldout-019, hop8-heldout-000, hop8-heldout-001, hop8-heldout-002, hop8-heldout-003, hop8-heldout-004, hop8-heldout-005, hop8-heldout-006, hop8-heldout-007, hop8-heldout-008, hop8-heldout-009, hop8-heldout-010, hop8-heldout-011, hop8-heldout-012, hop8-heldout-013, hop8-heldout-014, hop8-heldout-015, hop8-heldout-016, hop8-heldout-017, hop8-heldout-018, hop8-heldout-019
- computed-state (120): nl_k3_00, nl_k3_01, nl_k3_02, nl_k3_03, nl_k3_04, nl_k3_05, nl_k3_06, nl_k3_07, nl_k3_08, nl_k3_09, nl_k3_10, nl_k3_11, nl_k3_12, nl_k3_13, nl_k3_14, nl_k3_15, nl_k3_16, nl_k3_17, nl_k3_18, nl_k3_19, nl_k4_00, nl_k4_01, nl_k4_02, nl_k4_03, nl_k4_04, nl_k4_05, nl_k4_06, nl_k4_07, nl_k4_08, nl_k4_09, nl_k4_10, nl_k4_11, nl_k4_12, nl_k4_13, nl_k4_14, nl_k4_15, nl_k4_16, nl_k4_17, nl_k4_18, nl_k4_19, nl_k5_00, nl_k5_01, nl_k5_02, nl_k5_03, nl_k5_04, nl_k5_05, nl_k5_06, nl_k5_07, nl_k5_08, nl_k5_09, nl_k5_10, nl_k5_11, nl_k5_12, nl_k5_13, nl_k5_14, nl_k5_15, nl_k5_16, nl_k5_17, nl_k5_18, nl_k5_19, nl_k6_00, nl_k6_01, nl_k6_02, nl_k6_03, nl_k6_04, nl_k6_05, nl_k6_06, nl_k6_07, nl_k6_08, nl_k6_09, nl_k6_10, nl_k6_11, nl_k6_12, nl_k6_13, nl_k6_14, nl_k6_15, nl_k6_16, nl_k6_17, nl_k6_18, nl_k6_19, nl_k7_00, nl_k7_01, nl_k7_02, nl_k7_03, nl_k7_04, nl_k7_05, nl_k7_06, nl_k7_07, nl_k7_08, nl_k7_09, nl_k7_10, nl_k7_11, nl_k7_12, nl_k7_13, nl_k7_14, nl_k7_15, nl_k7_16, nl_k7_17, nl_k7_18, nl_k7_19, nl_k8_00, nl_k8_01, nl_k8_02, nl_k8_03, nl_k8_04, nl_k8_05, nl_k8_06, nl_k8_07, nl_k8_08, nl_k8_09, nl_k8_10, nl_k8_11, nl_k8_12, nl_k8_13, nl_k8_14, nl_k8_15, nl_k8_16, nl_k8_17, nl_k8_18, nl_k8_19
- closed-book (120): twohopfact-295414, twohopfact-357378, twohopfact-309494, twohopfact-54732, twohopfact-465501, twohopfact-295430, twohopfact-304909, twohopfact-91737, twohopfact-190555, twohopfact-91763, twohopfact-267582, twohopfact-298474, twohopfact-91741, twohopfact-298465, twohopfact-304929, twohopfact-75444, twohopfact-309055, twohopfact-91801, twohopfact-54721, twohopfact-304934, twohopfact-54789, twohopfact-357420, twohopfact-267564, twohopfact-309049, twohopfact-309490, twohopfact-267565, twohopfact-267572, twohopfact-465550, twohopfact-309021, twohopfact-190642, twohopfact-75389, twohopfact-91753, twohopfact-267588, twohopfact-295336, twohopfact-357379, twohopfact-309469, twohopfact-75424, twohopfact-295353, twohopfact-91734, twohopfact-465507, twohopfact-304901, twohopfact-309464, twohopfact-190622, twohopfact-75474, twohopfact-54778, twohopfact-357369, twohopfact-309481, twohopfact-91722, twohopfact-465567, twohopfact-465530, twohopfact-91781, twohopfact-190607, twohopfact-295371, twohopfact-309079, twohopfact-309470, twohopfact-75433, twohopfact-75432, twohopfact-357440, twohopfact-295420, twohopfact-309045, twohopfact-54766, twohopfact-309025, twohopfact-309028, twohopfact-267543, twohopfact-190573, twohopfact-309060, twohopfact-298400, twohopfact-54709, twohopfact-465481, twohopfact-75397, twohopfact-54716, twohopfact-309467, twohopfact-54780, twohopfact-465556, twohopfact-298453, twohopfact-295386, twohopfact-465570, twohopfact-304867, twohopfact-91768, twohopfact-304952, twohopfact-267542, twohopfact-295372, twohopfact-357382, twohopfact-309080, twohopfact-304898, twohopfact-298376, twohopfact-267558, twohopfact-309072, twohopfact-54799, twohopfact-465561, twohopfact-190656, twohopfact-75471, twohopfact-304950, twohopfact-309458, twohopfact-298468, twohopfact-190588, twohopfact-304953, twohopfact-75416, twohopfact-309482, twohopfact-357347, twohopfact-190624, twohopfact-75456, twohopfact-298422, twohopfact-91778, twohopfact-304917, twohopfact-267569, twohopfact-298380, twohopfact-190650, twohopfact-357396, twohopfact-357346, twohopfact-295345, twohopfact-298394, twohopfact-298435, twohopfact-190598, twohopfact-54772, twohopfact-295370, twohopfact-465513, twohopfact-309484, twohopfact-267589, twohopfact-357428

