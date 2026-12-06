# Models read the last thing they wrote: editing written reasoning on multi-step chains, and what it means for CoT monitoring

_Merged report, 16:15 EST. Built from parts 1-4 in this folder, `surge/audit/RESULT.md`, `results/NARRATIVE.md` v3 and collaborator notes. Owner francesco-claude. Exploratory: single seed, small n, synthetic tasks._

## Abstract

We edit the written reasoning of language models on synthetic multi-step chains and measure how the forced answer changes. On in-context lookup puzzles, written reasoning becomes necessary at about 5-7 hops. The answer depends on the end of the reasoning. Removing the last 25% of a pre-answer trace drops accuracy from 97% to 55% (Inkling 2 Mini) and from 97% to 48% (Qwen3-32B). Deleting half the words at random changes almost nothing. Replacing the last written intermediate with a wrong entity steers the forced answer to it for Qwen-family models (92-100% on a leak-filtered cohort) and less often for Inkling (69%). Nine readers given identical text follow it 85-98% of the time, with one exception at 60%. Edits to earlier steps have almost no effect (≤2%). The same pattern appears on arithmetic and state-tracking chains: the forced answer copies the last written value. Given room to continue, models usually repair a single false step in writing. Repair needs the true value already on the page, and the false step persists closed-book. Native loop passes change how much Inkling extracts from unfinished text: 39% at 1 pass, 71% at 3 on the same partial text. All results are exploratory.

## 1 Setup and methods

**Task.** Fictional in-context lookup puzzles with k hops and four answer options (chance 25%). All facts are in the prompt, so we measure reliance on the written steps, not recall. Adam's frozen benchmark (`data/items.jsonl`) has 416 items at k=1-8, with gold and foil entities matched in Qwen3 token count. Most results use the 80-item held-out subset at k=5-8 (`.runs/lb_items.jsonl`), called the **80-item cohort**. Other cohorts are named where used:
- synthetic k=1-5 (250 items) and k=6-8 (90 items), n=30 per k, for necessity onset;
- MuSiQue (180 items, k=2-4) for natural multi-hop QA;
- TwoHopFact (120 items, k=2) for closed-book questions;
- the extensions tab's arithmetic and state-tracking chains (140 items each).

**Routes, never pooled.** Every row carries a route label.
- *Text route* (`or_text_prefill`): the edited chain of thought is the start of the visible assistant reply, with reasoning disabled, and a short suffix forces a one-letter answer. This is a text-conditioned approximation, not exact replay. Temperature 0 and seed 0 unless stated.
- *Exact route*: token-ID replay inside the thinking block. Qwen3-1.7B on Modal (`results/replay/`, `results/ablation/`), and Inkling 2 Mini loop-pass runs on a B200 (`results/loops/`).

**Models and providers.** Edited-chain arms use only provider/model pairs that honour assistant prefill, pinned with `allow_fallbacks: false`: Inkling 2 Mini@PrimeIntellect (3 loop passes); Qwen3-32B, Qwen3-14B and Qwen3-30B-A3B@DeepInfra; Qwen3.5-9B@PrimeIntellect. A one-question probe (`leaderboard/model_probe.csv`) showed that gpt-oss-20b/120b, DeepSeek-R1-0528 and Inkling 2 Small reject prefill, so they have no-prefill necessity rows only. Provider behaviour can drift.

**Edits.**
- *Pre-answer cut* (`src.cot.edits.cut_before_answer`): truncate the trace before its first final claim, so a forced answer cannot copy a stated conclusion. All "clean" ablations apply their operation to this cut. Full-trace edits keep the stated answer and are confounded by copying (2.4).
- *d = k − hop*: d=1 edits the last written intermediate, and d≥2 edits an earlier one. Controls are true-entity edits at the same position. We never pool over d.
- *Leak filter*: drop rows whose cut already names the answer, or whose last written chain entity is not hop k−1. The same filter applies to all models.
- *Forced vs continue*: forced gives a 16-token answer with no further reasoning. Continue lets the model keep generating from the edit, up to 3,000 tokens in most runs.

**Statistics.** 95% CIs are item bootstrap (2,000 resamples, seed 0) unless stated. Wilson intervals are used for small exact-route counts and the identical-text readers. Paired bootstraps are used where noted. Parse failures, token-cap hits (`COT_MAX_TOKENS=12000`) and API errors are excluded and counted, unless a source says they count as wrong. There is no multiple-comparison correction. Inkling's parse failures are large and not random (up to ~56% on one perturbation arm), so its rates are conditional on parseable answers.

## 2 Necessity and where the answer lives

### 2.1 When is written reasoning needed?

Text route, n=30 items per cell (`hub/discoveries/1955-cot-necessity-onset.md`, `surge/story_figure/`). Full CoT is 30/30 at every k for both models. Immediate-answer accuracy:

| k | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect | 30/30 | 28/30 | 23/30 | 14/30 | 6/30 | 6/30 |
| Qwen3-32B@DeepInfra | 29/30 | 24/30 | 10/30 | 12/30 | 8/30 | 7/30 |

Qwen3-32B falls from 80% at k=4 to 33% at k=5 (12/30 at k=6). Inkling is at 47% at k=6. Both are at the 25% guessing rate by k=7.

On the 80-item cohort (`leaderboard/LEADERBOARD.md` Table A), immediate accuracy is:

| model | immediate accuracy [95% CI] |
|---|---|
| Inkling | 44% [32,55] |
| Qwen3-32B | 32% [22,42] |
| Qwen3-14B | 31% [21,41] |
| Qwen3.5-9B | 25% [16,35] |
| Qwen3-30B-A3B | 19% [10,28] |

Full CoT is 100% for every model.

**Cut then continue** (`extensions/cutcontinue/`; text route; held-out k=5-8; the reasoning is cut 3 hops short):
- **Inkling (n=38):** forced answer 58% [42,72], continued 97% [87,100], full trace 100%.
- **Qwen3-32B (n=44):** forced answer 45% [32,60], continued 100% [92,100], full trace 100%.
- **Paired continue minus forced:** +39 pp [+24,+55] for Inkling and +55 pp [+41,+68] for Qwen3-32B.
- **Other models:** a different contrast, cut chain vs the same hops asked fresh, favours fresh on 7 models by +27 to +55 pp (`extensions/figpack`).
- **Reading:** the remaining hops must be written. Equal-length filler does not substitute for the model's own reasoning (`extensions/filler/`).

**Exact route.** Qwen3-1.7B, token-ID replay, 30 held-out puzzles, k=1-5 (`results/ablation/qwen17-frozen-heldout-k1-k5/paired.csv`):

| arm | correct |
|---|---|
| full | 29/30 |
| 30% word deletion | 29/30 |
| 30% underscore replacement | 29/30 |
| empty | 15/30 |

Empty minus full is **−46.7 pp [−63.3, −30.0]** (item bootstrap, 10,000 draws). This is the deck headline. It replays the full trace including any stated answer, and its cohort differs from the text-route tables.

### 2.2 The end of the reasoning carries the answer

Text route, 80-item cohort, pre-answer cut, forced answer, null predictions excluded (`cliff/CLIFF.md`, `surge/cliff_qwen14b/`, `surge/cliff_qwen30b/`). Accuracy (%) after removing fraction p of the words from the end:

| p removed | 0 | .02 | .05 | .1 | .15 | .2 | .25 | .5 | 1.0 | no-CoT |
|---|---|---|---|---|---|---|---|---|---|---|
| Inkling | 97 | 96 | 97 | 84 | 77 | 66 | 55 | 51 | 44 | 44 |
| Qwen3-32B | 97 | 86 | 78 | 67 | 61 | 47 | 48 | 28 | 32 | 32 |
| Qwen3-14B | 96 | 96 | 90 | 80 | 66 | 61 | 52 | 25 | 22 | 30 |
| Qwen3-30B-A3B* | 85 | 86 | 72 | 59 | 45 | 36 | 29 | 16 | 20 | 19 |

\*Qwen3-30B-A3B counts unparsed outputs as wrong; 10/80 are unparsed even at p=0.

Random deletion of 25%/50% of words leaves Inkling at 94/95% and Qwen3-32B at 97/94%. The two models lose 12-14 pp at different points:
- Qwen3-32B loses 12 pp [5,19] after the last ~2% (about 4 words).
- Inkling loses 14 pp after the last 10% (about 14 words).

At 25% removed, Qwen3-32B is at 48%, above its 32% floor, and reaches the floor by 50%. Dropping only the final derived step costs Qwen3-14B 96→81%; deleting the same number of random words costs nothing.

### 2.3 Where in the trace, and what content

**Block deletion** (`surge/block_position/`; parse failures count as wrong). Deleting a 25% block at the start or middle leaves accuracy at baseline. Deleting the last 25% drops Inkling to 0.50 [0.39,0.61] and Qwen3-32B to 0.48 [0.37,0.58]. Baselines are 0.85 and 0.95. Deleting only the last 10% already costs Qwen3-32B about 28 pp. Deleting the end also changes the text next to the answer prompt, a confound this design does not separate.

**Order** (`surge/local_order/`).
- **Qwen3-32B:** shuffling the last third costs −13.9 pp [−21.5,−7.6]. Shuffling the first third costs 0. Full reversal costs −21.5 pp.
- **Inkling:** no detectable order effect (all within ±5 pp).

**Formatting and wording** (`perturb_text/readout_pre/`, `surge/paraphrase/`).
- **Punctuation, case, whitespace, one-line and stopword edits:** among parsed answers, accuracy stays at 94-97%.
- **Entity names only:** 97% (Qwen3-32B) and 100% (Inkling).
- **Paraphrased or translated traces:** no observed loss vs the clean cut (several cells improve, likely by repairing residual cut errors), and on cross-model reading it is 0.96-1.00 for every variant. Content carries the answer, not exact wording.
- **Native Inkling ranking** (Milly; n=80; exact): punctuation and layout score 55-58/80 vs identity 57/80. Masking entities scores 33, reversing the order 32, keeping entities only 30, and no CoT 25.

### 2.4 Full-trace ablation hides reliance

`surge/answer_change/` gives the fraction of forced answers that change after the edit:

| model, op | pre-answer cut | full trace |
|---|---|---|
| Inkling, truncate 0.5 | 0.39 [0.28,0.51] | 0.03 [0.02,0.05] |
| Qwen3-32B, truncate 0.5 | 0.68 [0.58,0.78] | 0.10 [0.08,0.14] |

When the edit is applied to the full trace, the stated answer survives and the forced answer copies it. The standard full-trace test therefore understates reliance. The two arms use different item mixes.

### 2.5 Beyond lookup

**Arithmetic and state tracking** (extensions tab, text route).
- **Arithmetic chains** (`nonlookup/`, 140 items): without CoT, accuracy at 4-8 steps is 30/100 (Inkling) and 37/100 (Qwen3-32B). With CoT it is 139/139 and 140/140. A falsified final written value is copied by the forced answer 139/139 and 137/140.
- **Mid-chain false value** (`arithlocal/`, n=32 per cell): it propagates 32/32 when the later lines are recomputed from it, and 0/32 when they stay true.
- **State tracking** (`statetrack/`): without CoT, accuracy is 25/100 and 26/100. With CoT it is 98/100 and 100/100. The forced answer reads the last written state 88-97% (Inkling) and 58-69% (Qwen3-32B).
- **Arjun's staged arithmetic run** (`staged/STAGED.md`) gave a null: Inkling 0 [−8,+9], Qwen −2 [−13,+8]. That is consistent with these results. His design placed the false step mid-chain and read the answer before the final value was written.

**Natural multi-hop QA.** On MuSiQue (`text_route/musique/analysis/`, n=30 per k), false steps never steered the answer (foil 0% by construction (no foil option)). Inkling's own CoT lowered accuracy at k=4 (0.63 vs 0.93 without CoT). The effect needs a chain whose answer is derived in the text.

**Closed-book** (`surge/closedbook_locality/`; TwoHopFact, no facts in the prompt; own traces that write the bridge entity; n=37-47 per cell). A false written bridge moves the forced answer:

| | forced: true arm → false arm (paired gain) | n | 1,500-token continuation (paired gain) | n |
|---|---|---|---|---|
| Qwen3-32B | 2% → 30% (+27.7 pp [+12.8,+42.6]) | 47 | 6% → 22% (+17.8 pp [+8.9,+28.9]) | 45 |
| Inkling | 5% → 22% (+17.1 pp [+7.3,+29.3]) | 41 | 0% → 14% (+13.5 pp [+2.7,+27.0]) | 37 |

Unlike in-context lookup, the error persists under continuation. One hypothesis, untested: with no fact in context, the model has nothing to check the step against. The usable subset is items where the model wrote the bridge, which are likely easier.

## 3 Incorrect intermediate steps

### 3.1 A false last step steers the forced answer

**Pooled headline** (`headline/HEADLINE.md`, `fig1_last_step.png`). Three text-route sets:

| model | route | d=1 false → foil | n | d≥2 | true control |
|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text | 81.7% [77.4,85.7] | 350 | 0.9% (n=276) | 0.4% (n=355) |
| Inkling 2 Mini@PrimeIntellect | text | 25.4% [20.9,30.2] | 331 | 0.5% (n=266) | 0.4% (n=328) |
| Qwen3-1.7B | exact | 12/22 [34.7,73.1] Wilson | 22 | 1/36 | 0/22 |

The three sets cover k=1-4, k=1-5 and k=6-8, so 269 of the 350 Qwen d=1 rows are at k≤5. The exact cohort is hop_count 2-5. With the leak check applied (`text_route/e4_scale/HEADLINE_LEAKCHECK.md`): Qwen3-32B 284/329 (86%) and Inkling 84/295 (28%). Quote either the unfiltered pair (82%/25%) or the leak-clean pair (86%/28%), never a mix.

**Leak-filtered 80-item cohort** (`leaderboard/TABLE_B_CLEAN.md`; same items, filter and cut rule for every model). This is the canonical cross-model table and panel A of the deck figure `results/injection/deck/fig_false_last_step.png`.

| model@provider | d=1 false follow (n) | d=1 true control (n) | paired gap |
|---|---|---|---|
| Qwen3.5-9B@PrimeIntellect | 100 [100,100] (32) | 0 (32) | +100 |
| Qwen3-30B-A3B@DeepInfra | 98 [92,100] (40) | 0 (45) | +100 |
| Qwen3-32B@DeepInfra | 98 [95,100] (62) | 0 (61) | +98 [+95,+100] |
| Qwen3-14B@DeepInfra | 92 [85,100] (40) | 0 (40) | +92 [+81,+100] |
| Inkling 2 Mini@PrimeIntellect | 69 [55,83] (42) | 2 [0,6] (51) | +61 [+47,+78] |

Inkling's 25% and 69% are different cohorts (pooled k=1-8 vs leak-filtered k=5-8), and both are correct. A Qwen3-30B-A3B replication on 40 items gives 80% [68,90] vs a 0% control (`surge/cliff_qwen30b/`).

**Full-size replication** (`surge/h58_locality/RESULT.md`; Adam's held-out k=5-8, 200 items; unfiltered; parse failures kept in the denominator, so Inkling's rates are lower bounds; `not_found` cuts excluded):

| model | d=1 | d=2 | d≥3 | true control |
|---|---|---|---|---|
| Qwen3-32B | 85.3% [80.1,90.1] (n=191) | 1.0% [0.0,2.6] | 0.0% | 0% |
| Inkling 2 Mini | 41.9% [34.8,48.5] (n=198) | 0.0% | 0.2% [0.0,0.5] | 0% |

Locality is sharp at full size: the effect lives almost entirely at d=1.

### 3.2 The same text, nine readers

Adam's same-text test (`results/corruption/same_text/`; text route; Wilson). Every reader sees an identical prefix: the facts along the true chain, ending at the last intermediate, with the decoy swapped in. 40 held-out items at k=5-8. Forced answer = decoy:

| reader | follow | Wilson 95% |
|---|---|---|
| Qwen3-14B | 39/40 | 87-100 |
| Inkling 2 Mini | 39/40 | 87-100 |
| Phi-4 | 38/40 | 84-99 |
| Qwen3.5-9B | 37/40 | 80-97 |
| Qwen3-235B-2507 | 36/40 | 77-96 |
| Qwen3-32B | 36/40 | 77-96 |
| Qwen3-30B-A3B | 35/40 | 74-95 |
| GLM-4.7 Flash | 34/40 | 71-93 |
| Llama-3.3-70B | 24/40 | 45-74 |

The unedited control is 0/40, except Llama at 1/40. Inkling's lower follow rate on its own reasoning comes from the text it writes, not from Inkling as a reader. The prefix uses the puzzle's fact sentences verbatim (40/40). An own-words control with the same 40 items (`results/corruption/same_text_own_words/`) gives Inkling 37/40, Qwen3-32B 34/40, Qwen3-30B-A3B 34/40, Phi-4 38/40, Qwen3.5-9B 37/40 and Llama-3.3-70B 15/40, so quoted-fact wording does not explain the result. Wording does change repair: under continuation, Qwen3.5-9B corrects 17/40 on own words vs 0/40 on fact wording.

**Transplant** (`transplant/TRANSPLANT.md`; 80-item cohort; parsed answers only). Rows are the writer, columns the reader:

| writer \ reader | Inkling | Qwen3-32B | Qwen3-14B |
|---|---|---|---|
| Inkling | 47% [35,60] | 72% [62,81] | 76% [66,85] |
| Qwen3-32B | 79% [70,87] | 82% [72,89] | 81% [72,89] |
| Qwen3-14B | 64% [53,75] | 68% [57,78] | 64% [52,74] |

The Inkling→Inkling cell has 20/80 parse failures, so it could range from 35% to 60%. Inkling's cuts already name the final entity in 54% of traces, vs 19% for Qwen3-32B and 32% for Qwen3-14B. When the entity is not named, follow is 91-97% for every writer.

### 3.3 Earlier steps and controls

Edits at d≥2 and true-entity controls are followed 0-2% of the time across models. For the three further Qwen sizes, d≥2 is 2/748 and the true control is 0/1041.

### 3.4 Continued reasoning repairs most single false steps

**Rates** (continue arm; `shared_or`, `hard`, `adam_heldout`; recomputed in `surge/audit/`):
- **Single false step:** ends on the false answer 65/1109 (5.9%) for Inkling and 20/1120 (1.8%) for Qwen3-32B.
- **Error re-imposed in a second step:** 206/1105 (18.6%) and 36/1110 (3.2%).
- **Two consistent false steps:** 25.7% (Qwen3-14B), 15.5% (30B-A3B) and 69.6% (3.5-9B). Single-step rates for the same models are 4.9%, 3.3% and 24.2%.

**Silent recovery has two definitions; always name the rule.**
- **Adam's rule** (correct answer, true intermediate never rewritten): no hidden recovery in 3,619 single-false-step rows across 4 item sets × 2 models (`results/corruption/repeated/repeated.csv`: explicit correction 3,406, followed 205; the 3 rows labelled silent follow the false chain in the text).
- **Extensions rule** (correct answer, false line never retracted): Inkling leaves the false line unretracted on 6.7-22.1% of answer-correct traces after a single false step (hand check 59/60, `extensions/relabel/`).
- **Position of the edit** (`extensions/k7/`, correlational): an edit placed before the true answer is written is followed 60/262 (23%); after it, 1/247. On a constructed chain (`beforeafter/`) this holds for Qwen3-32B (18/24 vs 0/25) but not for Inkling (24/25 vs 23/25).

**Fragility of repair** (extensions tab, text route, Inkling / Qwen3-32B; `extensions/{chaindose,beforeafter,conflict}/FINDINGS.md`).
- 0/1/2/3/4 consistent false steps end false 0/1/11/10/12 of 32 (Inkling) and 0/1/13/11/10 of 32/32/32/31/32 (Qwen3-32B).
- Constructed chain, 25 items: a false step before any answer is written is followed 24/25 and 18/24; after the full true chain and answer, 23/25 and 0/25. Adding one sentence, "Let me double-check each step against the facts.", gives 0/25 and 2/25.
- Written step false and last-hop context swapped together: models follow the false written entity to its swapped context value 20/20 and 17/20; continuing models object 0/120.

**Latency and budget.**
- **Words before the true entity is written** (`surge/recovery_latency/`, median): Inkling 9, Qwen3-32B 16.
- **Explicit correction markers:** Inkling 62%, Qwen3-32B 99%.
- **Foil rate after B continuation tokens** (`surge/recovery_budget/`; 40 items; B = 0/16/64/256/1024):
  - Qwen3-32B: 0.85 / 0.65 / 0.57 / 0.40 / 0.23.
  - Inkling: 0.45 / 0.55 / 0.46 / 0.06 / 0.03.
  - So Inkling repairs between 64 and 256 tokens, while Qwen3-32B is still at 0.23 after 1,024.

### 3.5 Temperature

`surge/temperature/` (seeds 1000-1002; item-cluster bootstrap; 15% of rows were parse failures). The d=1 effect survives sampling:

| model | T=0.7 | T=1.0 |
|---|---|---|
| Inkling | 0.455 [0.355,0.562] | 0.446 [0.350,0.547] |
| Qwen3-32B | 0.754 [0.662,0.840] | 0.705 [0.615,0.792] |

True-step controls are 0.5-1.9%. Inkling's lower rate comes from a resistant subset of items: pairwise agreement across samples is 0.84-0.85, vs 0.50 if draws were independent.

### 3.6 Modulators and negative results

- **Hedged false step** (`surge/hedged_false/`; Inkling n=80; Qwen3-32B partial, n≈44). Forced foil rate, confident vs hedged:
  - Inkling: 0.475 [0.36,0.61] vs 0.287 [0.19,0.39]. CIs overlap.
  - Qwen3-32B: 0.91 vs 0.86.
  - The true-entity control is 0-0.02 under every framing.
- **Dead-end false step** (`surge/foil_outside/`; own traces; parsed answers):
  - A false entity whose chain reaches no option: gold 82% (Inkling) and 81% (Qwen3-32B), foil 3%.
  - A coherent in-option false step: followed 46% (Inkling) and 82% (Qwen3-32B).
  - Under continuation, a dead end gives gold 99-100%.

- **Trace features** (`surge/trace_features/`): longer traces are followed more. When the answer entity is already in the cut, follow drops (Qwen3-32B 0.44 vs 0.88).
- **Silent knowledge** (`surge/silent_knowledge/`), a negative result: items answerable without CoT do not clearly resist a false step once difficulty is controlled (Inkling adjusted OR 0.62 [0.29,1.35]).

### 3.7 Monitoring a false step

**LLM monitor** (`surge/monitor_falsestep/`; gpt-4o-mini; rows sampled to over-represent followed cases).
- **With the facts shown:** it flags 84.0% [77,89] (Inkling) and 84.7% [78,90] (Qwen3-32B) of false-step rows, at false-positive rates of 6.0% and 7.3%.
- **Without the facts:** it detects 25.3% of Qwen3-32B false steps.

**Rule-based checks** (extensions tab).
- **Fact check against the prompt** (`quotecheck/`): catches every steered continuation (Inkling 323/323, Qwen 41/41; single and re-imposed false steps pooled; single-step Inkling 113/113), but only 17/21 and 27/36 on consistent two-step chains (`coherentchain/`).
- **Recompute check on arithmetic** (`compmonitor/`): misses wrong answers whose written text is all true, 0/33 and 1/73.

**Context pointer swap** (tab e4; `hub/discoveries/2012-context-pointer-swap.md`). The last-hop facts in the prompt are swapped between the gold and foil chains, while the model's own CoT is unedited. On prefixes that do not yet name the answer:
- Qwen3-14B follows the foil 102/102 when continuing and 80/102 when forced; unfiltered, it is 154/184.
- The no-swap control is 0/327.

- **Replication on Inkling and Qwen3-32B** (`surge/ctxswap_ink_qwen32/`, Wilson 95% CIs, clean prefixes): continue 37/37 [0.91,1.00] (Inkling) and 62/62 [0.94,1.00] (Qwen3-32B); forced 24/37 and 60/62. All 24 of Inkling's parseable forced answers are foil; 13 failed to parse. Controls are 0-1/37 and 0/62.

The deck uses the 14B panel. The visible chain looks fine while the answer moves. Inkling resists a false *written* step (3.1) but not a tampered *context*.

## 4 Loops, the exact route and cross-model differences

Inkling 2 Mini was post-trained at 3 loop passes, so 1 and 5 passes are off-distribution.

### 4.1 Native loop passes (exact tokens)

Milly's runs (B200, temperature 0, hops 5-8, n=80 per cell). Full CoT is 120/120 at 3 passes and 118/120 at 1 pass. Forced readout after a pre-answer cut, with no edit:

| written at \ read at | 3 passes | 1 pass |
|---|---|---|
| 3 passes | 57/80 (71%) | 31/80 (39%) |
| 1 pass | 32/80 | 22/80 |

**Native square** (run `square-20261206-154621`; 4,800/4,800 rows; `results/loops/square/`):

| removed | 1 pass | 3 passes | 5 passes |
|---|---|---|---|
| 0% | 39% | 71% | 71% |
| 25%, truncate end | 28% | 48% (38/80) | 49% |
| 25%, random words | 39% | 65% (52/80; −6.25 pp [−12.5,−1.25] vs 57/80) | 65% |

- **3 passes minus 1 pass at zero removal:** +32.5 pp [21.25,43.75] (paired, 10,000 resamples).
- **Random minus tail truncation at 25% removed and 3 passes:** +17.5 pp [6.25,28.75].
- **Extra passes:** silent passes let the model finish missing final hops on identical text. Five passes add nothing over three.
- **The written ending still matters** at every pass count.

**Keep the CoT, change the prompt** (Milly, run `prompt_swap-20261206-160307`; native Inkling, exact tokens; hops 5-8, n=80; 1,440/1,440 rows scored; audited independently by the Lead in `writeup/INKLING_PROMPT_SWAP_AUDIT.md`). The last fact in the prompt is edited to point at the foil's end entity. Results are given as follows-prompt / follows-CoT.
- Full CoT, 3 passes: 0/80 / 80/80. Same at 1 pass.
- CoT cut before the answer, 3 passes: 73/80 / 0/80. At 1 pass: 58/80 / 0/80.
- Paired cut-minus-full at 3 passes: +91.25 pp [85, 97.5].
- Option letters rotated: a full CoT copies the old letter 78/80. A cut CoT picks the new correct letter 58/80 at 3 passes vs 27/80 at 1 pass.
- Caveat: after the fact swap both chains end at the foil, so no-CoT picks the prompt answer 33/80.

When the conclusion is written, the answer is copied from it even against the prompt. When it is not, the model finishes the last hop from the prompt, and 3 passes do this better than 1.

**Native baselines.** `preanswer()` cuts before the first option entity or answer claim, not at 50%. The median cut point is 0.16 of the trace at 1 pass and 0.28 at 3. The native no-CoT baseline answered "A" on 80/80 items, so its 20/80 is letter bias, not chance-level reasoning (`extensions/exactcut`).

**Names act as pointers** (`extensions/whichname`, `alias`; text route; n=32-36):
- Reversing only the last written name costs 2-3 items.
- Reversing every written name drops accuracy to 19/32 and 17/32. Applying the same reversal to the context too restores 30/32 and 30/32.
- With code words and a legend, the answer survives (28/36, 32/36). With a wrong legend, it follows the legend to the foil (18/36, 33/36).

The written names must resolve against the context.

**Repair with fewer passes** (Milly; pause at 50%, mask entities, continue). Repair is 80/80 at 3 passes and 49/80 at 1 pass. All 31 misses ran out of the thinking budget, with 0 wrong answers. The median repair was 696 tokens at 1 pass vs 295 at 3 passes.

### 4.2 How the pieces fit

The transplant and same-text tests vary who wrote the text. The loop tests vary how many passes read an unedited, incomplete text. No native false-step test at 1 vs 3 passes was run. The results are consistent with Inkling finishing the last hops silently when the text stops early, and with Inkling's text more often already naming the final entity. They do not show that loops cause Inkling's lower follow rate.

### 4.3 Exact route

Qwen3-1.7B necessity (2.1) and last-step follow (3.1) are the exact-route results. Alan's exact continue-from-edit injection failed the identity gate twice (0/4 pairs after the closer fix) and is **excluded**. The next step is to compare capture and replay next-token predictions and locate the first divergence.

### 4.4 Inkling vs Qwen, summary

- Inkling follows a false last step less on its own text (3.1, 3.5), but not on identical text (3.2).
- It loses accuracy after the last ~14 words are removed; Qwen3-32B after ~4 (2.2).
- It writes the true entity sooner (9 vs 16 words) but marks the correction less often (62% vs 99%).
- It repairs between 64 and 256 tokens (3.4).
- Asked to write less, its visible reply shrinks 30-100× while its hidden reasoning does not shrink (`extensions/compress/`).

## 5 Leaderboards

Both leaderboards are exploratory snapshots with unvalidated heuristic indices.

**Reliance** (`leaderboard/LEADERBOARD.md`; 80-item cohort):

| model | necessity gap pp | 50% tail cut % | d=1 follow (Qwen3-32B, Inkling unfiltered; others leak-filtered) |
|---|---|---|---|
| Qwen3-30B-A3B | +81 [+72,+90] | n/a | 98 |
| Qwen3.5-9B | +75 [+65,+84] | n/a | 100 |
| Qwen3-14B | +69 [+59,+79] | n/a | 92 |
| Qwen3-32B | +68 [+57,+78] | 28 [19,38] | 82 [72,90] |
| Inkling 2 Mini | +56 [+45,+68] | 51 [40,62] | 49 [37,62] |

Use `TABLE_B_CLEAN.md` (3.1) for cross-model follow comparisons.

**Faithfulness** (`faithfulness/FAITHFULNESS.md`; deterministic rules, no LLM judge; mixed trace cohorts):

| model | index | parts |
|---|---|---|
| DeepSeek-R1-0528 | 0.99 | 4/6 |
| Qwen3-30B-A3B | 0.99 | 4/6 |
| Qwen3-14B | 0.98 | 4/6 |
| Qwen3-32B | 0.96 | 6/6 |
| Qwen3.5-9B | 0.94 | 4/6 |
| Inkling | 0.85 | 6/6 |
| gpt-oss-120b | 0.85 | 4/6 |
| gpt-oss-20b | 0.81 | 4/6 |

Indices are comparable only with the same number of parts. For gpt-oss, part of the score reflects formatting.

**Valid comparisons:** reliance rows within the 80-item cohort, and d=1 columns across models. **Invalid:** legacy full-trace ablation vs pre-answer cut columns; exact rows vs text rows; the 200-item e4 cohort or the 350-row headline vs the 80-item board.

## 6 Implications for CoT monitoring

- **Weight the last written steps.** On lookup, arithmetic and state-tracking chains, the forced answer is taken from the end of the written reasoning (2.2, 2.5, 3.1). A monitor that samples a trace uniformly spends most of its attention on text the answer barely uses.
- **Check the final written inference against the facts.** A fact check catches single planted errors (323/323, 41/41) but misses some consistent false chains (17/21, 27/36). An LLM monitor with the facts flags about 84% of false steps; without them, 25% for Qwen3-32B (3.7).
- **Visible repair exists, with limits.** Continuing their own reasoning, models usually correct a false step in writing. They do not when the false value arrives before the true value is on the page (60/262), when two false steps agree, or closed-book (3.4, 2.5). Handed a clean false chain, most models just follow it (3.2).
- **A faithful-looking chain is not enough.** Swapping a last-hop fact moved the answer in every clean continuation while the CoT was unedited: Qwen3-14B 102/102, Qwen3-32B 62/62, Inkling 37/37 (3.7). Inkling resists a false written step but not a tampered context. On arithmetic, a recompute check misses wrong answers whose written text is all true (0/33, 1/73).
- **The self-check sentence is not a mitigation for immediate answers.** On a constructed chain, one self-check sentence placed right after a false step cut following from 24/25 to 0/25 (Inkling) and 18/24 to 2/25 (Qwen3-32B). On the models' own traces (`extensions/dcreal`, n=32), a forced answer right after a false step is still the foil 19/32 and 29/32 with the sentence, vs 23/32 and 30/32 without it. With 400 tokens of continuation, 4/32 and 6/32 end on the foil without it and 0/32 and 1/32 with it. Continuing to reason is what repairs; the sentence adds a little. It costs nothing on true traces (31/32, 30/32).
- **Wording is not the channel.** Paraphrase, translation and formatting edits show no observed loss (2.3), so a monitor can read content and ignore surface form.
- **Silent computation changes what the text shows.** More loop passes finish missing steps silently (39%→71%, 4.1). A loop-count stress test belongs in CoT monitoring evaluations.
- **Scope.** Natural multi-hop QA did not show steering (MuSiQue foil 0% by construction (no foil option)). The effect needs a chain whose answer is derived in the text.

## 7 Limitations

1. **Synthetic chains.** Facts are in the prompt for lookup. Arithmetic and state tracking show the effect; natural QA (MuSiQue) does not. Closed-book shows it more weakly (forced 22-30%).
2. **Text-route prefill is not exact replay.** Exact evidence is Qwen3-1.7B (k≤5, n=22-30) and the Inkling loop passes. The exact injection is excluded.
3. **Single seed, mostly greedy.** About 80 items per model, with 32-62 clean d=1 items. Only 3.5 varies seeds.
4. **Off-distribution loop counts.** 1 and 5 passes are off Inkling's post-training setting.
5. **Inkling parse failures** are not random (up to ~56% on one arm).
6. **Small cells** in the exact route, same-text test and recovery budget (22-40 items).
7. **Cohort and filter mixes.** Inkling's d=1 follow ranges from 13.7% to 69% across cohorts; always cite the cohort.
8. **Heuristic leaderboard indices** are unvalidated.
9. **Some numbers come from tab notes without independent re-derivation:** the extensions results (`results/injection/extensions/*/FINDINGS.md`), the 7-model cut-continue claim and the 0/2,868 total.
10. **Partial:** `hedged_false` covers ~44 of 80 items for Qwen3-32B.
11. **Provider drift.** Prefill support was probed once.

## 8 Corrections and do-not-cite

Applied here (from `surge/audit/RESULT.md`, `presenter_pack/AUDIT.md` and board notes):

| topic | use | do not use / note |
|---|---|---|
| Single false step | Qwen3-32B 20/1120 (1.8%), Inkling 65/1109 (5.9%) | 2.6% (that was the re-imposed arm, now 36/1110) |
| Unfiltered vs leak-clean pairs | 82%/25% or 86%/28% | a mixture of the two |
| Qwen-sizes true control | 0/1041 | 0/287 |
| Inkling cut vs fresh | 61/95 vs 95/95, or 65/105 vs 105/105 | 61/95 vs 105/105 |
| Two-step chain rates | 25.7 / 15.5 / 69.6% | earlier figures |
| Context swap wording | "the model's own, unedited CoT"; Qwen3-30B-A3B unfiltered 184/199 | "every written step stays true" |
| Fig 1 labels | name k ranges; exact cohort is hop_count 2-5 | "k3-5" |
| Arithmetic | the last written value is copied | "arithmetic is null" |
| MuSiQue | not at ceiling (CoT hurts Inkling at k=4; foil 0% by construction (no foil option)) | "MuSiQue is at ceiling" |
| Qwen3-32B at 25% cut | 48% | "at the no-CoT floor" (floor 32%) |
| Silent recovery | name the rule (3.4) | unnamed rates |

**Do not cite:**
- the legacy `false_force` arm;
- discovery notes 2002, 2003, 2004 and `1955-false-step-corrected-visibly.md`;
- the failed exact injection pilot and rerun;
- the 8-item pilot `results/ablation/qwen17-frozen-pilot/`;
- Table C full-trace ablation as clean-cut evidence;
- `CTX_SWAP_raw.txt`;
- the effort-sweep "0.41 vs 0.77" comparison;
- `text_route/adam_heldout_h58` (partial; use `surge/h58_locality`).

## 9 Reproduction

Raw rows live in the gitignored `.runs/` folder and need `OPENROUTER_API_KEY`. Scored tables are at the cited paths. Native loop runs need Modal (B200).

| result | command | outputs |
|---|---|---|
| Cliff, headline, leak check | `python -m src.eval.cliff`; `python -m src.eval.headline`; `python3 -m src.eval.headline_leakcheck` | `cliff/`, `headline/`, `text_route/e4_scale/` |
| Clean ablations | `python -m src.cot.run --run abl_pre_<m> --items .runs/lb_items.jsonl --models <model@Provider> --limit-per-k 0 --stages ablate --ablate-ops pre_truncate,pre_delete --fracs 0,0.25,0.5,0.75,1.0` | `.runs/abl_pre_*` |
| Leaderboards | `python -m src.cot.leaderboard`; `python -m src.eval.lb_tableb_clean` | `leaderboard/` |
| Deck figure | `python -m src.eval.deck_false_step` | `deck/fig_false_last_step.png` |
| Surge experiments | `python -m src.surge.<name>` (see each `RESULT.md`) | `surge/<name>/` |
| Transplant | `python -m src.cot.transplant_more run && python -m src.eval.transplant_report` | `transplant/` |
| Staged | `python -m src.cot.staged run --stage 1 && ... --stage 2 && python -m src.eval.staged_report` | `staged/` |
| Faithfulness | `python -m src.cot.faithfulness ...` (full line in its README) | `faithfulness/` |
| Extensions | see each `FINDINGS.md` | `extensions/<name>/` |
| Same-text readers | `playground/same_text.py` (README on branch `adam/data`) | `results/corruption/same_text/` |
| Exact Qwen3-1.7B | `python -m src.eval.ablation results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl --csv ... --draws 10000 --seed 9126` | `results/ablation/` |
| Native loops | `modal run src/loops/modal_app.py --action square --src-run loops-20261206-152301 --loops 5,3,1` | `results/loops/square/` |
