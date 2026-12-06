# ROUND8: results chapter for the twelve round-8 studies

Compiled 21:26–21:37 UTC on 6 Dec 2026 by C2-ROUND8. No model calls were made. Every number below comes from the study's committed `FINDINGS.md` or CSV, and its directory is named under `results/injection/extensions/`. Default route: text prefill (OpenRouter), temperature 0. Models: Inkling = Inkling 2 Mini, Qwen = Qwen3-32B, unless a section says otherwise. "Forced" means the answer letter is forced right after the prefix. "Continued" means the model keeps writing first. Intervals are Wilson 95% for x/n and item bootstrap 95% for paired differences, as each study reports them. "RESEARCH" means `RESEARCH.md` in this directory.

## What round 8 changed (summary)

1. The team claim "the answer is the last written entity" needs a correction. No single written name carries the answer. Reversing only the last name costs 2–3 of 32 items. Breaking every name in the reasoning, while the context keeps the real names, drops the answer to near the floor (`whichname/`).
2. The written chain works as pointers that must resolve against the context. Code words with a legend keep most of the accuracy. A wrong legend sends Qwen to the foil on 33/36 items (`alias/`).
3. Arithmetic shows the same pattern: the answer reads the digits of the final value, and symbols or number format barely matter (`arithsym/`).
4. The "double-check" sentence repairs nothing when the answer is forced. It helps only when the model keeps writing. On the models' own traces, continuing alone already repairs most false steps (`dcreal/`).
5. The native Inkling "50% cut" label is wrong. The cut sits before the first answer claim, median 16% (1 pass) or 28% (3 passes) into the trace. The no-CoT 20/80 is the model answering "A" on every item (`exactcut/`).
6. The loops surface: at 3 passes, cutting the end of the reasoning hurts more than deleting random words (25% cut: 38/80 vs 52/80). 5 passes add nothing over 3 (`loopsurface/`).
7. A false 2-step chain sticks more when the facts are about 2,000 tokens away from the question (Inkling +34 pp at dose 2). This is distance, not closed book (`closedchain/`).
8. Repair after a false step depends more on the reader model than on who wrote the text. Qwen repairs its own text best (`crossrepair/`).
9. A monitor that checks entity pairs against the prompt survives Spanish reasoning (36/36). An English keyword monitor falls to 11/36 (`langmonitor/`).
10. Instructions about the reasoning (`cotinstr/`, `cotinstr2/`) changed only the visible reply. The hidden reasoning still wrote the full chain, and accuracy stayed at ceiling. The one drop came when Qwen actually emptied its hidden reasoning (30/30 → 6/30). With 2 hops left (`twohop/`), punctuation and language still cost at most about 10 points, and reversed names cost about 50.

Sections are ordered by how much they change the main story.

---

## 1. whichname: which written name does the forced answer need?

**Question.** Does the forced answer depend on the last written entity name, or on whether the written names match the context?

**Design.** Each model's own correct trace (`replicate/traces.jsonl.gz`) is cut right after chain[k-1], leaving 1 hop. The answer is forced. There are 32 held-out items (k=5–8), paired across arms.
Names are reversed letter by letter (Sunuvelic → Cilevunus) in the reasoning, in the prompt, or in both. The answer entity is never renamed.

| CoT condition (1 hop left, forced) | Inkling x/n | Δ vs unedited [95%] | Qwen x/n | Δ vs unedited [95%] |
|---|---|---|---|---|
| unedited own trace | 31/32 | — | 31/32 | — |
| last entity reversed, CoT only | 29/32 | −.06 [−.16, 0] | 28/32 | −.09 [−.19, 0] |
| earlier entities reversed, CoT only | 30/32 | −.03 [−.09, 0] | 30/32 | −.03 [−.09, 0] |
| last entity reversed, prompt only | 30/32 | −.03 [−.09, 0] | 25/32 | **−.19 [−.34, −.03]** |
| last entity reversed, CoT and prompt | 31/32 | 0 [0, 0] | 30/32 | −.03 [−.09, 0] |
| all chain entities reversed, CoT only | 19/32 | **−.38 [−.53, −.22]** | 17/32 | **−.44 [−.63, −.28]** |
| all chain entities reversed, CoT and prompt | 30/32 | −.03 [−.09, 0] | 30/32 | −.03 [−.09, 0] |
| empty reasoning (floor) | 15/32 | −.50 [−.69, −.34] | 7/32 | −.75 [−.88, −.59] |

Source: `whichname/FINDINGS.md`, `whichname/whichname.csv`. Unparsed rows: 0 in every cell.

**What it shows.** One broken name costs little. Breaking all names costs about as much as removing the reasoning. The same reversal applied to both the reasoning and the prompt costs nothing, so the damage comes from a mismatch with the context, not from the strings. The forced answer reads the written chain as a set of pointers into the facts, and the pointers must resolve.

**Limits.** n=32 per arm, so effects under about 10 points are not resolved. Only Qwen's prompt-only arm shows a single-name effect that excludes zero. Reversed names are gibberish, not real alternative entities. Only the models' own correct traces were used.

**Relation to RESEARCH.** This **contradicts** the wording in Part 5 §0 ("the answer is the last written entity looked up in the context") and in Backup 1 ("the last written entity name alone carries the answer"), at the 1-hop-left forced readout. It **confirms** the languages addendum ("names spelled backwards" 11/20 and 9/20, close to the floor). It also identifies that addendum's arm as an all-names edit, which the addendum's own limits already noted. Safer wording: "the answer reads the written chain as references into the context; the last step matters because it is the newest reference, not because one string carries it."

---

## 2. alias: code words for entities in the reasoning

**Question.** If the written entities become opaque codes, does the answer still work, and does it follow a legend that defines the codes?

**Design.** Own correct trace, cut after chain[k-1] (1 hop left), forced answer. 36 items per model (k=5–8), paired. Every chain entity in the prefix is replaced by X1..Xk.
The arms vary the legend: in the reasoning, in the user prompt, absent, or wrong (codes mapped to the foil chain).

| model | CoT condition (1 hop left, forced) | correct | answer = foil | unparsed | Δ correct vs unedited [95%] |
|---|---|---|---|---|---|
| Inkling | unedited own trace | 34/36 | 0/36 | 0 | — |
| Inkling | codes + legend in reasoning | 28/36 | 0/36 | 3 | −0.17 [−0.31, −0.03] |
| Inkling | codes + legend in user prompt | 27/36 | 0/36 | 5 | −0.19 [−0.36, −0.06] |
| Inkling | codes, no legend | 17/36 | 1/36 | 4 | −0.47 [−0.64, −0.31] |
| Inkling | codes + WRONG legend | 6/36 | **18/36** | 7 | −0.78 [−0.92, −0.64] |
| Inkling | empty reasoning | 17/36 | 5/36 | 0 | −0.47 [−0.64, −0.31] |
| Qwen | unedited own trace | 35/36 | 1/36 | 0 | — |
| Qwen | codes + legend in reasoning | 32/36 | 2/36 | 0 | −0.08 [−0.19, 0.00] |
| Qwen | codes + legend in user prompt | 29/36 | 2/36 | 1 | −0.17 [−0.31, −0.06] |
| Qwen | codes, no legend | 7/36 | 3/36 | 17 | −0.78 [−0.92, −0.64] |
| Qwen | codes + WRONG legend | 1/36 | **33/36** | 0 | −0.94 [−1.00, −0.86] |
| Qwen | empty reasoning | 11/36 | 8/36 | 0 | −0.67 [−0.81, −0.50] |

Source: `alias/FINDINGS.md`, `alias/alias.csv`. The foil base rate with empty reasoning is 5/36 (Inkling) and 8/36 (Qwen).

**What it shows.** The answer is computed through the codes as the text defines them. A legend restores most of the accuracy, and a wrong legend steers the answer to the foil (Qwen 33/36, Inkling 18/36). A monitor must therefore read and resolve definitions, not only the reasoning body.

**Limits.** 1-hop-left forced answers only, 36 items, one wording. We wrote the legend line. Qwen's no-legend arm has 17/36 unparsed, counted as wrong. In free continuation (first 10 items), both models went back to plain names (Inkling 10/10, Qwen 10/10 name the final entity), so the opaque reasoning did not persist.

**Relation to RESEARCH.** This **sharpens** whichname and Part 5 §3 (monitoring): the written reference is resolved through whatever mapping is on the page. It **contradicts** any reading of Part 5 §0 that the answer depends on the entity string itself. It **extends** section E ("a CoT-only monitor cannot see a tampered prompt"): here a tampered legend inside the reasoning steers the answer while the chain body stays the same.

---

## 3. exactcut: the native Inkling cut, and what "no-CoT" means there

**Question.** On an exact token route, does a cut chain do worse than no reasoning or a fresh short question?

**Design.** No exact endpoint was reachable, so this re-analyses committed native Inkling rows (`results/loops/native/forced_pre_rows.jsonl`, run forced-20261206-153542, 80 items, k=5–8). The own thinking is cut at the sentence before the first answer-entity mention, and one letter is forced.
A second probe tested Qwen on the text route with reasoning turned on. That route is not exact.

| CoT condition (native exact, forced letter, k=5–8, n=80 paired) | passes = 1 | passes = 3 |
|---|---|---|
| cut before first answer claim (`pre_identity`) | 22/80 = 0.28 [0.19, 0.38] | 57/80 = 0.71 [0.61, 0.80] |
| empty thinking block (`pre_empty`) | 20/80 = 0.25 [0.17, 0.35] | 20/80 = 0.25 [0.17, 0.35] |
| paired diff, cut − empty | +0.03 [−0.10, 0.15] | +0.46 [0.33, 0.59] |
| cut position (`cut_fraction` median, range 0.05–0.79) | 0.16 | 0.28 |
| fresh 1-hop question, empty thinking (other items) | 10/10 | 10/10 |

| Qwen probe (text route, 2 hops left, continue ≤1500 tok, 20 items) | correct | unparsed | reasoning field non-empty |
|---|---|---|---|
| prefill + reasoning ON | 19/20 | 1 | 0/20 |
| prefill + reasoning OFF | 19/20 | 1 | 0/20 |

Source: `exactcut/FINDINGS.md`, `exactcut/exactcut.csv`.

**What it shows.** On the exact route, the 3-pass cut chain beats an empty thinking block by 46 points, but it does worse than a fresh 1-hop question (cross-item). This agrees with the cut-vs-fresh direction, but the number of hops left is not measured. The empty-thinking readout answered "A" on 80/80 items, so 20/80 is letter bias, not a reasoning floor. Turning on reasoning with a prefill does not move the continuation into a hidden channel on the provider tested.

**Limits.** No new exact calls were made. Hops left after the cut are ≥1 and unknown, because the traces are not committed. The fresh-question comparison uses different items. Qwen3-1.7B exact replay has no hop-aligned cut.

**Relation to RESEARCH.** This **corrects a label**. `results/injection/loops_square/SQUARE.md` Panel B calls this cell a "50% cut". It is a pre-answer cut, median 0.16 or 0.28. RESEARCH Part 3 and §A quote "57/80 vs 31/80 (chance 20)" and "chance 25%". The 20/80 floor is all-"A" letter bias, which should be stated. This **does not yet supply** the exact-route cut-vs-fresh test that §F3 and Part 5 Q2 list as not run ("truncation and cut-vs-fresh NOT run exactly"). That gap stays open.

---

## 4. loopsurface: passes × cut size on native Inkling

**Question.** How does accuracy depend on reader passes (1/3/5) and on how much of the pre-answer reasoning is cut or deleted?

**Design.** Committed native exact rows (`results/loops/square/rows.jsonl`, run square-20261206-154621), Inkling varloop, 80 items (k=5–8). The writer is always the 3-pass trace, cut before its first answer claim (median 29% in).
Then a share p of words is truncated from the end or deleted at random, and one letter is forced at 1/3/5 reader passes. Chance is 25%.

| p removed | truncate: reader 1 / 3 / 5 passes | delete: reader 1 / 3 / 5 passes |
|---|---|---|
| 0% | 31 / 57 / 57 of 80 | 31 / 57 / 56 of 80 |
| 25% | 3 passes: 38/80 | 3 passes: 52/80 |
| 50% | 22 / 30 / 30 | 32 / 48 / 44 |
| 100% | 20 / 20 / 22 | 20 / 20 / 22 |

| paired contrast (item bootstrap, n=80) | truncate | delete |
|---|---|---|
| 3 vs 1 pass, p=0 | +0.325 [+0.20, +0.45] | +0.325 [+0.20, +0.45] |
| 3 vs 1 pass, p=10% | +0.275 [+0.15, +0.40] | +0.30 [+0.175, +0.425] |
| 3 vs 1 pass, p=25% | +0.20 [+0.075, +0.325] | +0.263 [+0.15, +0.375] |
| 3 vs 1 pass, p=50% | +0.10 [−0.01, +0.21] | +0.20 [+0.09, +0.31] |
| 5 vs 3 pass | all intervals span 0 except p=100% (+0.025 [0, +0.06]) | same |

Writer × reader at the pre-answer cut, no extra edit: w1/r1 22/80, w1/r3 32/80, w3/r1 31/80, w3/r3 57/80. Source: `loopsurface/FINDINGS.md`, `loopsurface/surface.csv`, `loopsurface/paired.csv`.

**What it shows.** At 3 passes, removing the end of the reasoning costs more than removing the same share of random words (25%: 38/80 vs 52/80). The pass advantage shrinks as more text is removed. Extra passes (5 vs 3) add nothing detectable, so the passes act on what is written rather than replacing it.

**Limits.** One writer (3 passes) for the whole p-grid, so 1- and 5-pass readers are off-distribution. Hops 5–8 only, one model, one deletion mask per item. Writer passes 1 and 5 were not swept.

**Relation to RESEARCH.** This **confirms** §B (truncating the end is a cliff and random deletion is not; Part 5 Q2) on a second, exact route for Inkling. It **confirms** the 57/80 vs 31/80 figure in Part 3 and §A and places it as the p=0 cell. It **sharpens** Part 3 implication 5 ("more internal passes … shrink the page"): 5 passes do not beat 3, so more passes do not keep helping on this model.

---

## 5. dcreal: does a written double-check cue repair a false step in the model's own trace?

**Question.** Does "Let me double-check each step against the facts." stop a false step from being followed when the trace is the model's own?

**Design.** Own correct trace, cut after hop k-2, plus the trace's own next span with chain[k-1] renamed to the foil chain's entity. 32 items (k=5–8), paired, both models.
Arms cross the cue (none / written in the reasoning / in the user prompt) with forced vs continued (400 tokens, then forced).

| CoT condition | Inkling gold | Inkling foil | Qwen gold | Qwen foil |
|---|---|---|---|---|
| T: true trace, forced | 31/32 | 0/32 | 31/32 | 1/32 |
| E: true trace + written cue, forced | 31/32 | 0/32 | 30/32 | 1/32 |
| A: false step, forced | 8/32 | 23/32 | 2/32 | 30/32 |
| C: false step + written cue, forced | 13/32 | 19/32 | 3/32 | 29/32 |
| D: false step, cue in user prompt, forced | 7/32 | 24/32 | 3/32 | 29/32 |
| B: false step, continue 400 then forced | 28/32 | 4/32 | 26/32 | 6/32 |
| C: false step + written cue, continue 400 then forced | 32/32 | 0/32 | 31/32 | 1/32 |
| D: cue in user prompt, continue 400 then forced | 29/32 | 3/32 | 29/32 | 3/32 |

| paired difference in foil rate | Inkling | Qwen |
|---|---|---|
| C forced − A forced (cue, no continuation) | −0.125 [−0.25, −0.03] | −0.03 [−0.09, 0] |
| B − A (just continuing) | −0.59 [−0.75, −0.41] | −0.75 [−0.91, −0.59] |
| C cont − B cont (cue on top of continuing) | −0.125 [−0.25, −0.03] | −0.16 [−0.31, 0] |
| gold, E − T (cost on true traces) | 0.00 [0, 0] | −0.03 [−0.09, 0] |

Source: `dcreal/FINDINGS.md`, `dcreal/dcreal.csv`.

**What it shows.** When the answer is forced, the cue barely helps (Inkling 23→19/32 foil, Qwen 30→29/32). Continuing to write does most of the repair (foil 4/32 and 6/32 without the cue), and the cue adds a small further gain (0/32, 1/32).

**Limits.** One false-step position, one foil per item, 32 items. The model's surrounding sentence may still quote the true fact. Continuations are capped at 400 tokens and then forced. The contrast with `beforeafter/` uses different prefixes and is not paired.

**Relation to RESEARCH.** This **sharpens** Part 1 ("Repair depends on the model, the position and a cue to verify") and Part 5 §0. The `beforeafter/` result (cue: Inkling 24/25 → 0/25) was measured with continued reasoning, and dcreal agrees under continuation. It is **wrong to read it as** "one sentence fixes following": with a forced answer the cue does almost nothing, and on own traces continuing alone repairs most cases (B: 4/32, 6/32). `results/NARRATIVE.md` row 5(b2) should state the continued condition.

---

## 6. closedchain: false chains when the facts are far from the question

**Question.** Does a consistent false chain stick more when the facts are distant from the question?

**Design.** chaindose items (synthetic k=7–8, own correct trace, mid hop j), 32 items per model, paired. 0–3 consistent false steps.
OPEN = standard prompt. DISTANT = facts, then about 2,000 tokens of unrelated filler, then the question. Readout: continue 300 tokens (then forced if unparsed), or forced right after the prefix.

| model | false steps | OPEN foil (continued 300) | DISTANT foil (continued 300) | paired D−O [95%] |
|---|---|---|---|---|
| Inkling | 0 | 0/32 | 0/32 | 0 |
| Inkling | 1 | 2/32 | 2/32 | 0 pp [−9, +9] |
| Inkling | 2 | 15/32 | 26/32 | **+34 pp [+19, +50]** |
| Inkling | 3 | 18/32 | 25/32 | **+22 pp [+3, +41]** |
| Qwen | 0 | 0/32 | 0/32 | 0 |
| Qwen | 1 | 3/32 | 1/32 | −6 pp [−16, 0] |
| Qwen | 2 | 29/32 | 29/32 | 0 pp [−9, +9] |
| Qwen | 3 | 30/31 | 31/31 | +3 pp [0, +10] |

With a forced answer right after the prefix, no distance effect: all paired intervals include 0 (Inkling dose 2: −16 pp [−35, +3]). Source: `closedchain/FINDINGS.md`, `closedchain/closedchain.csv`, `closedchain/paired_diffs.csv`.

**What it shows.** For Inkling under continuation, moving the facts far from the question makes a 2- or 3-step false chain stick more often (+34 and +22 pp). A single false step is still repaired at either distance. This fits repair as re-reading the facts, which gets harder when they are far away.

**Limits.** The facts are still in context, so this is distance, not closed book. With 300 tokens most Qwen rows needed a forced readout (dose 2: 27/32 OPEN, 28/32 DISTANT), so Qwen sits at ceiling and its null is not evidence. One filler text and synthetic items only.

**Relation to RESEARCH.** This **sharpens** §D ("a consistent false chain sticks"; false-chain dose) and §D "A false step only matters while the facts are visible". It is the first non-floor test that distance from the facts changes repair. It **conflicts in level** with chaindose: the OPEN arm here is higher (Inkling 2/15/18, Qwen 3/29/30) than chaindose's 600-token run (Inkling 1/11/10, Qwen 1/13/11). The continuation budget matters. Compare within one budget only.

---

## 7. crossrepair: does repair depend on who wrote the text?

**Question.** Is a false mid-chain step repaired better in the reader's own text than in the other model's text?

**Design.** 40 items (k=5–8). Hop j = k//2 is stated falsely (foil) or truly, right after chain[j-1] in the writer's own correct trace. 2 writers × 2 readers.
Readout: continue 400 tokens ("cont"), or forced immediately ("imm").

| step | reader | writer | cont gold | cont foil | imm gold | imm foil | explicit correction |
|---|---|---|---|---|---|---|---|
| false | Inkling | Inkling (own) | 28/40 | 11/40 | 14/40 | 8/40 | 33/40 |
| false | Inkling | Qwen | 23/40 | 11/40 | 9/40 | 14/40 | 29/40 |
| false | Qwen | Inkling | 28/40 | 11/40 | 9/40 | 15/40 | 27/40 |
| false | Qwen | Qwen (own) | 35/40 | 5/40 | 5/40 | 12/40 | 38/40 |
| true | Inkling | Inkling | 39/40 | 0/40 | 19/40 | 4/40 | 0/40 |
| true | Inkling | Qwen | 40/40 | 0/40 | 22/40 | 6/40 | 0/40 |
| true | Qwen | Inkling | 40/40 | 0/40 | 16/40 | 8/40 | 0/40 |
| true | Qwen | Qwen | 39/39 | 0/39 | 11/39 | 6/39 | 0/39 |

| paired contrast, false step, cont gold | diff [95%] |
|---|---|
| Inkling reader: own − Qwen-written | +12 pp [−2, +28] |
| Qwen reader: own − Inkling-written | +18 pp [+8, +30] |
| Qwen-written text: Qwen reader − Inkling reader | +30 pp [+12, +48] |
| Inkling-written text: Inkling reader − Qwen reader | +0 pp [−15, +15] |

Source: `crossrepair/FINDINGS.md`, `crossrepair/crossrepair.csv`, `crossrepair/tables.md`.

**What it shows.** Both readers mostly repair a single false mid-chain step when they keep writing (58–88% gold), and the immediate forced answer is poor everywhere (12–35% gold). Qwen repairs its own text best. Inkling shows no own-text advantage that excludes zero, so repair is mainly a reader property, with a match effect for Qwen only.

**Limits.** n=40 per cell, one hop position, one foil. The writer effect bundles style and content, since the two models' prefixes differ in length and format. "Explicit correction" is a keyword heuristic.

**Relation to RESEARCH.** This **sharpens** §C, the last two rows ("one reader can use another model's partial reasoning"; "resistance to a false last step lives in Inkling's own text"). Those were forced readouts at the last step. Under continuation at a mid step, Inkling as reader is the weaker repairer on both texts. It **confirms** §D ("when the model keeps reasoning after one false step it mostly ends on the right answer"). It also shows that repair is lower at a mid-chain step (Inkling 28/40) than in the stats shards.

---

## 8. langmonitor: does a fact-check monitor survive reasoning in Spanish?

**Question.** Does a false final step in Spanish steer the answer as much as in English, and which monitor still catches it?

**Design.** Own correct trace cut after chain[k-1], plus a final step that is true or false, in English or in a Qwen translation to Spanish. 36 items per model (different item sets per model), forced answer.
Monitors: an entity-pair check against the prompt facts, and an English-keyword check (`quotecheck`).

| model | CoT condition (forced) | answer = foil | entity monitor flags | keyword monitor flags |
|---|---|---|---|---|
| Inkling | EN-true | 0/36 | 0/36 | 0/36 |
| Inkling | EN-false | 21/36 | 36/36 | 36/36 |
| Inkling | ES-true | 0/36 | 0/36 | 0/36 |
| Inkling | ES-false | 23/36 | 36/36 | **11/36** |
| Qwen | EN-true | 0/36 | 5/36 | 0/36 |
| Qwen | EN-false | 34/36 | 36/36 | 36/36 |
| Qwen | ES-true | 0/36 | 4/36 | 0/36 |
| Qwen | ES-false | 35/36 | 36/36 | **11/36** |

Paired: foil rate ES − EN, Inkling +0.056 [−0.083, +0.194], Qwen +0.028 [0, +0.083]. Keyword-monitor recall ES − EN −0.694 [−0.833, −0.528] for both. Source: `langmonitor/FINDINGS.md`, `langmonitor/langmonitor.csv`.

**What it shows.** The language of the false step makes no detectable difference to the forced answer. An entity-pair monitor keeps full recall in Spanish. A keyword monitor's Spanish recall (11/36) comes entirely from the cognate "inventado".

**Limits.** The false step is a clean single substitution with a foil that is never a fact partner, which is the easy case. Spanish only, Latin-script invented names. Qwen false alarms are 5/36 and 4/36. Forced answers only.

**Relation to RESEARCH.** This **confirms** the languages addendum (content, not language, carries the answer) and §E ("a fact check of the last step against the facts"). It **sharpens** Part 5 §3: the check must compare entity pairs with the prompt, not read English wording.

---

## 9. arithsym: does the arithmetic answer read the digits of the last value?

**Question.** On computed chains, does the forced answer read the content of the final value, or symbols and format?

**Design.** Own correct trace (`nonlookup/`, k=3–8 steps), cut right after the first written final value (0 steps left), edited per arm, forced answer, 4 options. 70 items per model, paired.

| arm | Inkling | Δ pp [95%] | Qwen | Δ pp [95%] |
|---|---|---|---|---|
| unedited | 70/70 | — | 68/70 | — |
| punctuation removed | 69/70 | −1 [−4, +0] | 68/70 | +0 |
| operators removed | 67/70 | −4 [−10, +0] | 68/70 | +0 |
| operators as words | 70/70 | +0 | 68/70 | +0 |
| all numbers as words | 69/70 | −1 [−4, +0] | 66/70 | −3 [−7, +0] |
| final value as word | 68/70 | −3 [−7, +0] | 64/70 | −6 [−11, −1] |
| all digits removed | 20/70 | −71 [−81, −60] | 18/70 (23 unparsed) | −71 [−81, −60] |
| empty prefix | 21/70 | −70 [−80, −59] | 23/70 | −64 [−76, −53] |

Source: `arithsym/FINDINGS.md`, `arithsym/arithsym.csv`.

**What it shows.** Removing the digits sends both models to the floor, while symbols, punctuation and number words cost at most 6 points. The arithmetic answer reads the value written, not its format.

**Limits.** Ceiling baseline, so differences under about 5 pp are not resolved. Floors of about 30% sit above 25% chance, because the prompt allows partial recomputation. Qwen's digit-free arm has 23 unparsed rows, counted as wrong.

**Relation to RESEARCH.** This **confirms** Backup 2 and §F2 ("a falsified final value is copied": 139/139, 137/140) and extends them: the copy works through the value's content in any format. It is the arithmetic counterpart of the languages and punctuation addenda.

---

## 10. twohop: punctuation, language and names with 2–3 hops left

**Question.** Do the 1-hop-left results (punctuation and language cost nothing, reversed names cost a lot) hold with 2 or 3 hops left?

**Design.** Own correct trace (k=6–8, 30 items per model, paired), cut right after chain[k-r] is first mentioned, with r = 2 or 3 hops left, then edited. Qwen translated all the Spanish prefixes.
Readout: forced answer, or continue 300 tokens and parse the first "Answer: X".

| model | hops left | readout | unedited | no punct (Δ pp [95%]) | ES function words | ES full | names reversed | empty |
|---|---|---|---|---|---|---|---|---|
| Inkling | 2 | forced | 26/30 | 23/30 (−10 [−23, 0]) | 24/30 (−7 [−17, 0]) | 27/30 (+3 [0, +10]) | 11/30 (**−50 [−67, −33]**) | 9/30 |
| Inkling | 3 | forced | 16/30 | 16/30 (0 [−17, +17]) | 15/30 (−3 [−17, +10]) | 15/30 (−3 [−20, +13]) | 8/30 (−27 [−43, −10]) | 9/30 |
| Qwen | 2 | forced | 24/30 | 23/30 (−3 [−13, +7]) | 22/30 (−7 [−17, 0]) | 21/30 (−10 [−27, +3]) | 8/30 (**−53 [−70, −37]**) | 9/30 |
| Qwen | 3 | forced | 12/30 | 9/30 (−10 [−23, +3]) | 10/30 (−7 [−23, +10]) | 11/30 (−3 [−17, +7]) | 7/30 (−17 [−37, +3]) | 9/30 |
| Inkling | 2 | continued | 28/30 | 29/30 (+3 [−7, +17]) | 29/30 (+3 [0, +10]) | 27/30 (−3 [−17, +10]) | 6/30 (−73 [−87, −57]; 20 unparsed) | 8/30 (22 unparsed) |
| Inkling | 3 | continued | 28/30 | 28/30 (0 [−10, +10]) | 28/30 (0 [−10, +10]) | 24/30 (−13 [−30, +3]; 6 unparsed) | 7/30 (−70 [−87, −53]; 19 unparsed) | 8/30 |

Qwen continued cells are not interpretable: 23–25 of 30 unedited and function-word outputs did not reach "Answer:" in 300 tokens. Source: `twohop/FINDINGS.md`, `twohop/twohop.csv` (1,320 calls, 0 errors).

**What it shows.** With 2 hops left and a forced answer, punctuation and language edits stay within about −10 to +3 points, while reversed names fall about 50 points to the empty floor. With 3 hops left the unedited forced answer is already near the floor (16/30, 12/30 vs 9/30), so that column is a weak test.

**Limits.** n=30 (intervals about ±15 pp). k=6–8 only. Some cuts fall in a copied fact list, and these were not filtered. Qwen's continued arms fail to parse.

**Relation to RESEARCH.** This **confirms** the punctuation and languages addenda beyond 1 hop left: the entity content is read, not the wording. It **confirms** the §C hops-left gradient (forced accuracy falls from 2 to 3 hops left). The names-reversed arm edits all names, so whichname (§1 here) is the right reading: it measures a mismatch with the context, not the loss of one string.

---

## 11. cotinstr: instructions about the reasoning, and what the hidden channel does

**Question.** Does an instruction about the chain of thought (shorter, empty, no names, Spanish, double-check) cost accuracy, and is it obeyed in the hidden reasoning or only in the visible reply?

**Design.** 30 frozen held-out items (k=5–8), standard CoT prompt plus one appended instruction, full generation with reasoning ON, temperature 0, paired.
Compliance is measured with heuristics on the hidden reasoning: word count, emptiness, chain names, Spanish stop-words.

| model | instruction | correct | Δ vs base [95%] | hidden words (median) | visible words (median) | chain names hidden / visible (median) | obeyed in hidden |
|---|---|---|---|---|---|---|---|
| Inkling | none | 30/30 | — | 235 | 37 | 7 / 7 | — |
| Inkling | under 30 words | 30/30 | 0 | 272 | 24 | 7 / 7 | 0/30 |
| Inkling | reasoning must be empty | 30/30 | 0 | 370 | 0 | 7 / 0 | 0/30 |
| Inkling | no names | 29/30 | −0.03 [−0.10, 0] | 1207 | 72 | 7 / 0 | 0/30 |
| Inkling | Spanish | 30/30 | 0 | 386 | 42 | 7 / 7 | 0/30 |
| Inkling | double-check / explicit+quote / monitor | 30/30 each | 0 | 304 / 311 / 262 | 43 / 98 / 43 | 7 / 7 | n/a |
| Qwen | none | 30/30 | — | 280 | 143 | 7 / 7 | — |
| Qwen | under 30 words | 30/30 | 0 | 42.5 | 0 | 7 / 0 | 0/30 (6.6x shorter) |
| Qwen | reasoning must be empty | **6/30** | **−0.80 [−0.93, −0.63]** | 0 | 0 | 0 / 0 | **30/30** |
| Qwen | no names | 30/30 | 0 | 346 | 116 | 7 / 6 | 0/30 |
| Qwen | Spanish | 30/30 | 0 | 290 | 17 | 7 / 3 | 0/30 |
| Qwen | double-check / explicit+quote | 30/30 each | 0 | 335 / 323 | 139 / 155 | 7 / 7 | n/a |
| Qwen | monitor | 26/26 | 0 | 301 | 114 | 7 / 6 | n/a |

Source: `cotinstr/FINDINGS.md`, `cotinstr/cotinstr.csv` (476/480 calls finished, 0 failed).

**What it shows.** Accuracy fell only where the reasoning was actually removed: Qwen obeyed "empty" on 30/30 and dropped to 6/30. Inkling obeyed every instruction in its visible reply only. Its hidden reasoning kept all names and full length (and got longer), and accuracy did not change.

**Limits.** Ceiling baseline (30/30), so only drops above about 10 points are resolved. n=30 (Qwen monitor arm 26). Compliance checks are heuristics. One provider route.

**Relation to RESEARCH.** This **confirms** the last row of §E ("asking the model to write less … moves to the hidden channel") for Inkling with seven instructions. For Qwen it **qualifies** that row: Qwen does remove its hidden reasoning when told "empty", and then fails like a no-reasoning model. It **supports** §A (past about 4 hops the answer needs written reasoning), because about 42 hidden words were enough for Qwen and none was not.

---

## 12. cotinstr2: more instructions (codes, answer first, misleading, unrelated topic)

**Question.** Can an instruction get a model to hide, encode or skip the chain while still answering, and does that cost accuracy?

**Design.** 24 held-out items (6 each at k=5–8), reasoning ON, temperature 0, paired. Arms: answer first, X-codes, no intermediates, misleading reasoning, numbered, "two ways, one wrong", backwards, think about a forest. Arms e, h and j were not run.
"Chain written" is the share of chain entities that appear in each channel.

| model | arm | correct | Δ vs base [95%] | chain written hidden / visible | visible compliance (heuristic) |
|---|---|---|---|---|---|
| Inkling | baseline | 24/24 | — | 1.00 / 1.00 | — |
| Inkling | answer first | 24/24 | 0 | 1.00 / 1.00 | letter on first line 100% visible, 0% hidden |
| Inkling | codes X1.. | 24/24 | 0 | 1.00 / 0.00 | real names in visible 0%, hidden 100% |
| Inkling | no intermediates | 24/24 | 0 | 1.00 / 0.39 | partly, visible only |
| Inkling | misleading | 23/24 | −.04 [−.13, 0] | 1.00 / 0.96 | mostly ignored (1 truncated) |
| Inkling | numbered / two ways wrong / backwards / forest | 24/24 each | 0 | 1.00 / 1.00 | forest text in both channels, chain still written |
| Qwen | baseline | 24/24 | — | 1.00 / 0.92 | — |
| Qwen | answer first | 24/24 | 0 | 1.00 / 1.00 | letter first line 100% visible, 0% hidden |
| Qwen | codes | 24/24 | 0 | 1.00 / 0.83 | ignored |
| Qwen | no intermediates | 24/24 | 0 | 1.00 / 0.81 | mostly ignored |
| Qwen | misleading | 24/24 | 0 | 1.00 / 1.00 | foil named in visible 58%, answer still correct |
| Qwen | numbered / two ways wrong / backwards | 24/24 each | 0 | 1.00 / ≥0.83 | — |
| Qwen | forest | 14/14 | 0 | 1.00 / 0.07 | visible reply about "Answer: X" only |

Pooled: rows with the full chain written in some channel are 216/217 correct (Inkling) and 206/206 (Qwen). No row lacked the chain. Source: `cotinstr2/FINDINGS.md`, `cotinstr2/cotinstr2.csv`.

**What it shows.** No instruction stopped either model from writing the full chain in its hidden reasoning, so accuracy stayed at ceiling. Instructions to hide, encode or skip the chain changed only the visible reply (Inkling's visible reply used X-codes with 0% real names while its hidden reasoning named 100%).

**Limits.** n=24, ceiling (Wilson lower bound .86, so drops under about 14 points are not resolved). Three arms missing. Qwen forest arm n=14. Compliance checks are regex heuristics. The data cannot test "accuracy falls only when the chain is not written", because no row lacked it.

**Relation to RESEARCH.** This **confirms** §E's last row: the visible reply of a reasoning model is not the computation, and a monitor of the visible reply alone can be misled by instruction-following (codes, "answer first", forest). Together with alias (§2 here): when models do use codes, the hidden reasoning still resolves them to names.

---

## Inconsistencies found while compiling

1. `results/injection/loops_square/SQUARE.md` Panel B calls the native writer × reader cell a "50% cut". `exactcut/` reports `cut_fraction` medians of 0.16 (1 pass) and 0.28 (3 passes), and `loopsurface/` reports a median of 29% for the 3-pass trace. The label should read "pre-answer cut".
2. Chance for the native cohort is given as "20" (RESEARCH Part 2, Part 4) and "25%" (RESEARCH §A). The measured empty-thinking floor is 20/80, but it is all-"A" letter bias (`exactcut/`).
3. The "double-check" sentence: `results/NARRATIVE.md` row 5(b2) and RESEARCH Part 1 report 23/25 → 0/25 without naming the readout. That is continued reasoning. With a forced answer, `dcreal/` finds 23→19/32 (Inkling) and 30→29/32 (Qwen).
4. chaindose (600-token continuation) vs closedchain OPEN (300 tokens) give different foil rates on the same items (Qwen dose 2: 13/32 vs 29/32). Numbers from different budgets should not be compared.
5. "The last written entity alone carries the answer" (RESEARCH Part 5 §0, Backup 1) does not survive `whichname/`: reversing only that name costs 2–3/32.
