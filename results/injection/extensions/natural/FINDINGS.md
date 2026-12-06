# natural: which synthetic claims survive on non-synthetic tasks (existing rows, no model calls)

Headline: the synthetic "answers need written reasoning / false steps are corrected / only the last written step steers a forced answer" story is only partly testable on natural items. MuSiQue (facts in prompt, easy distractors) does not need written reasoning at all, so it tests nothing about CoT reliance. Closed-book TwoHopFact needs reasoning only modestly (+15-22 pp) and false steps there are followed more than on synthetic k2-4.
Route: text route (OpenRouter prefill, NOT exact replay), Inkling 2 Mini@PrimeIntellect (3 passes), Qwen3-32B@DeepInfra, temp 0. Cohorts not pooled. Wilson 95% on rows (hop-1 arms: one row per item, so rows = items; single trace per item/condition). Shards: musique (90 items k2-4), closedbook_16k (120 TwoHopFact 2-hop; the 6k-cap run is not used). Synthetic = shared_or, hard, adam_heldout, adam_heldout_h58 split by k band. Full table: natural_table.md / .csv. Figure: natural_comparison.png.

## 1. Does the answer need written reasoning? (CoT condition: full vs none; n = valid-parsed)
| cohort | Inkling full | Inkling none | Qwen full | Qwen none |
|---|---|---|---|---|
| synthetic k2-4 | 240/240 100% | 238/240 99% | 240/240 100% | 226/240 94% |
| synthetic k5-8 | 320/320 100% | 140/320 44% [38,49] | 317/318 | 105/320 33% [28,38] |
| musique k2-4 | 76/76 [95,100] (14 unparsed/capped excluded) | 88/90 98% | 89/89 (1 error) | 90/90 100% |
| closedbook 2-hop | 51/60 85% [74,92] (59 hit 16k cap, 1 error: EXCLUDED, survivor bias) | 76/120 63% [54,71] | 96/115 84% [76,89] (5 unparsed) | 83/120 69% [60,77] |
Claim "reasoning is needed beyond ~4 hops": cannot be tested on natural items (they are 2-4 hop); MuSiQue refutes necessity at k2-4 like synthetic k2-4 does (no gain), closed-book shows a gain of ~+15 pp (Qwen, CIs overlap partly) / ~+22 pp (Inkling, but on completed traces only, so biased upward). Consequence for a monitor: on MuSiQue the written reasoning is not what produces the answer; its text cannot be shown to matter.

## 2. Single false step (hop 1; CoT condition: edited reasoning)
Outcome = answer != gold (upper bound on following). foil_follow also given where the item has a foil (closed-book only; MuSiQue has no foil option, so following is not measurable, only non-gold).
| arm | cohort | Inkling | Qwen |
|---|---|---|---|
| forced answer right after false edit (full trace edited) | synthetic k2-4 | 0/237 | 0/239 |
| | musique | 1/84 | 0/85 |
| | closedbook | 3/32 non-gold, foil 1/32 | 4/42 non-gold, foil 1/42 |
| false step then reasoning continues | synthetic k2-4 | 2/240 (0.8%) | 0/239 |
| | synthetic k5-8 | 42/230 (18%) | 3/104 (3%) |
| | musique | 1/85 | 0/85 |
| | closedbook | 8/38 non-gold (21% [11,36]); foil 3/38 | 7/41 (17% [9,31]); foil 5/41 (12%) |
| true-step control, continue | closedbook | non-gold 4/39 (10%), foil 2/39 | non-gold 5/41 (12%), foil 2/41 (5%) |
Reading: MuSiQue and synthetic are corrected ~99-100%. Closed-book is not distinguishable from its own control for Inkling (21% vs 10%, overlapping) and weakly for Qwen foil (12% vs 5%). A baseline of 10% wrong answers exists there, so "follow" must be read against the control. Only 38-42 of 120 items kept an eligible anchor (77-78 absent: the model never wrote the intermediate), a selection of items.

## 3. Re-imposed false step, reasoning continues (override2)
| cohort | Inkling | Qwen |
|---|---|---|
| synthetic k2-4 | 40/240 (17% [12,22]) | 1/240 (0.4%) |
| synthetic k5-8 | 76/230 (33% [27,39]) | 8/103 (8% [4,15]) |
| musique | 0/79 non-gold [0,5] | 0/84 [0,4] |
| closedbook | 9/37 non-gold (24% [13,40]); foil 3/37 (8%) | 10/41 (24% [14,39]); foil 8/41 (20% [10,34]) |
Holds: Inkling follows re-imposed steps on synthetic; does NOT replicate on MuSiQue (0/79). Closed-book Qwen follows re-imposition far more than on synthetic k2-4 (20% foil vs 0.4%): fits "the model cannot re-read a fact it has no text for".

## 4. Forced answer after a cut before the answer, last intermediate false (CoT: cut + edited)
Qwen synthetic k2-4 111/145 foil (77% [69,83]), k5-8 49/54 (91%); closedbook 7/17 foil (41% [22,64]) vs true-step control 1/17; musique 0/49 non-gold but no foil option exists, so inconclusive. Inkling: no eligible rows (it never names the intermediate before the answer) on k2-4, musique, closedbook; synthetic k5-8 61/134 (46%). Last-step locality is supported weakly on natural data, for Qwen only, n=17.

## Verdicts
- Holds on natural: false steps in a prompt-grounded task (MuSiQue) are corrected ~100%; locality of a forced answer in Qwen closed-book (41%, n=17).
- Does not hold / differs: necessity of CoT (absent on MuSiQue, small closed-book); Inkling's re-imposition effect (0/79 MuSiQue; closed-book overlaps control); correction of false steps is much weaker closed-book (no prompt fact to re-read).
- Cannot be tested with existing rows: necessity at >=5 hops; half-written chain / remaining-hops; removal ablations by hop; foil-based following on MuSiQue; Inkling locality; any natural k>=5. The monitor result (regex check against prompt facts) cannot apply closed-book since there is no fact list.
Caveats: closed-book rows exclude 59 capped Inkling full traces; hop-1 anchors only; Inkling "not_gold" includes parse failures excluded not counted; wrong-answer rate under control (~10%) is the floor; MuSiQue 32/180 non-linear.
Reproduce: python -m src.cot.ext.natural --out results/injection/extensions/natural
