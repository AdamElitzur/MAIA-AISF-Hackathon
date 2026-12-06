# DECK_v2: our lane's part of the talk, 8 main slides and 6 backups

Built on `results/injection/extensions/narrative/03_deck.md` (the old deck; the path in the brief, `narrative/03_deck.md`, is under `results/injection/extensions/`). Compatible with `results/NARRATIVE.md` (v4): that page has 5 team slides (setup, method, trace removal costs answers, edit lands where, what a monitor should check) plus proposed 4b. Our 8 slides map onto them as follows: slides 1-2 are the team's 1-3, slides 3-6 are 4b and the extension of 4, slide 7 is the team's 4 (Inkling loops), slide 8 is the team's 5. If the team gets only 5 slides, give slides 1, 2, 3, 6 and 8 and move the rest to backup.

**Conventions.** Every number is `x/n` with the source directory under `results/injection/extensions/` (shortened to `ext/`) unless a different path is given. Route is text prefill (OpenRouter, temperature 0) unless marked "exact". Models: Inkling = Inkling 2 Mini, Qwen = Qwen3-32B unless named. Cohorts are not pooled. "Forced" = answer forced at once after the edited text; "continued" = model keeps writing (400-500 tokens, named per cell). Figures named `compile/fig_*.png` are being made by sibling agents; I have not seen them, so slide titles are written to the finding, not to the figure. Numbers marked (old) are carried from the old deck or NARRATIVE and their source file was spot-checked only where stated.

**Status of round 8.** Final: twohop, loopsurface, whichname, alias, arithsym, langmonitor, exactcut, dcreal, crossrepair, closedchain. Pending at 21:29 UTC: cotinstr and cotinstr2 (no FINDINGS.md; first numbers in `/tmp/claude-0/s/288306329970/scratchpad/team/LOG.md` only). They appear only in backup 1 and are marked preliminary. twohop became final at 21:28 (`ext/twohop/FINDINGS.md`).

## Where round 8 changes an earlier claim (say these out loud or in Q&A)

1. **"The answer is the last written entity" becomes "the answer is read through the written names as pointers into the context."** `ext/whichname`: reversing only the last written entity costs Inkling 29/32 vs 31/32 unedited and Qwen 28/32 vs 31/32; reversing all chain entities in the reasoning drops them to 19/32 and 17/32; reversing them in the reasoning AND the prompt gives 30/32 for both. A consistent rename costs nothing. `ext/alias`: with a wrong code legend the forced answer follows the legend, foil 33/36 (Qwen) and 18/36 (Inkling). So the strings are not what matters; the names must resolve against the context. A real false entity is still followed (slide 3), because it resolves to a plausible foil chain.
2. **The double-check mitigation shrinks.** Old deck and NARRATIVE: "one added sentence drops following a false step from 23/25 to 0/25 (Inkling)". That mixes two arms. In `ext/beforeafter` (constructed gold chain, 500-token continuation) 23/25 is the arm with the false step AFTER the full true chain and answer; the sentence was tested on the arm with the false step and nothing after: Inkling 24/25 to 0/25, Qwen 18/24 to 2/25. On the models' OWN traces (`ext/dcreal`, 32 items) the sentence does little by itself: forced foil 23/32 to 19/32 (Inkling), 30/32 to 29/32 (Qwen). With 400 tokens of continuation it takes foil from 4/32 to 0/32 (Inkling) and 6/32 to 1/32 (Qwen), but the models mostly repair own traces without it. Say "helps in constructed chains; on real traces the gain is a few items".
3. **The "50% cut" label on the native Inkling loops cell is wrong.** `ext/exactcut`: the cut is made before the first mention of an answer entity, median 16% (1 pass) and 28% (3 passes) of the way into the trace (range 5-79%); hops left are unmeasured (at least 1). `ext/loopsurface` agrees (median 29%). Call it "the pre-answer cut".
4. **The Inkling 3-vs-1-pass gap is a reader effect on a 3-pass-written trace** (`ext/loopsurface`: writer 3 passes, reader 1/3/5). With a 1-pass writer and 1-pass reader the same pre-answer cut scores 22/80, against 20/80 for an empty thinking block (+0.03 [-0.10, 0.15], `ext/exactcut`). Do not say "more passes finish the missing steps" without "on the 3-pass-written text".
5. **Cut-vs-fresh "not clutter" holds for Inkling and Qwen3-32B but not Qwen3.5-9B.** `ext/thirdmodel`: the identical-fact-list contrast for Qwen3.5-9B is +3 pp [-8, +15] (the plain cut-vs-fresh gap there is +27 [13, 40]). The old deck said the gap stays.
6. **"Repair is a property of the model's own text" is only half true.** `ext/crossrepair`: Qwen reads its own text better than Inkling's (35/40 vs 28/40 gold after a continuation, +18 pp [+8, +30]); Inkling reads both writers about the same (28/40 own vs 23/40 Qwen-written, +12 [-2, +28]).

---

## Main slides

### Slide 1. We edit a model's own reasoning on invented puzzles and see whether its answer follows
- **Figure:** `ext/playcheck/playground.png`
- **Bullets:**
  - Puzzle: a chain of 1-8 invented facts, four answer options (chance 25%), facts stay in the prompt. Models: Inkling, Qwen3-32B, plus Qwen3-14B, Qwen3-30B-A3B, Qwen3.5-9B, Llama-3.3-70B, Phi-4, GLM-4.5-Air (source: `ext/replicate`, `thirdmodel`, `visible`, `otherfam`).
  - Edits: swap one step for a wrong entity, delete or rename words, cut the end, change a prompt fact. Then force an answer or let the model keep writing.
  - Routes: text prefill for nearly all numbers; exact token replay only for Qwen3-1.7B (Alan) and Inkling loops (Milly). Never pooled.
- **Speaker note (40 words):** "Safety work reads a model's reasoning to see what it is doing. That only helps if the answer depends on what is written. We test it directly: edit the written reasoning, keep the question fixed, and see whether the answer moves. Puzzles use invented facts."
- **Likely question:** Is the edit the model's hidden state? One line: No; on the text route the edit is the start of the model's reply, and two exact-replay checks (Qwen3-1.7B, Inkling loops) agree in direction.

### Slide 2. Past about four to five hops a model has to write its reasoning; below that it does not
- **Figure:** `ext/figpack/fig2_hops_needed.png`
- **Bullets:**
  - Nothing written, 7-8 hops: Inkling 12/60 and Qwen3-32B 15/60 correct, both indistinguishable from guessing (chance 25%; `ext/capacity`). Full reasoning: 240/240 for each (old, `ext/figpack`).
  - Hop count where silent accuracy is halfway to chance: Inkling 5.40 [5.05, 5.70], Qwen3-32B 4.35 [4.05, 4.90], 240 items each (old, `ext/capacity`).
  - Exact route, Qwen3-1.7B, 30 held-out items, 1-5 hops: full trace 29/30, empty trace 15/30 (`ext/exactcut` quoting `results/replay/qwen17-frozen-heldout-k1-k5`).
- **Speaker note (40 words):** "First question: does the model need to write at all? On short chains no, it answers with nothing written. Past about five hops it is guessing, and with reasoning it is near perfect. So the text is doing work on hard problems, not decoration."
- **Likely question:** Is the threshold fixed? One line: No; it is one or two steps for arithmetic and state tracking (`ext/figpack`, `ext/capacity`), and we did not test natural questions that are not at ceiling.

### Slide 3. Force an answer after a false last step and the answer follows it; the same edit one step earlier does nothing
- **Figure:** `compile/fig_headline.png` (4-panel summary; use the panel on forced follow of a false last step; if it is absent use `results/injection/headline/fig1_last_step.png`)
- **Bullets:**
  - Qwen3-32B: false last step followed 286/350 (82%), false step two or more back 7/749, true step 4/1101 (`results/injection/headline`). Inkling in the same cohort: 84/331 (25%); another cohort 65/192 (34%) (old, same source). Quote Inkling with its cohort.
  - Arithmetic chains, own trace cut after the final value: forced answer copies a falsified final value 139/139 (Inkling) and 137/140 (Qwen) (`ext/nonlookup`, old); with the correct final value read 70/70 and 68/70 (`ext/arithsym`).
  - Same readout, reasoning in Spanish: a false last step in Spanish gives foil 23/36 (Inkling) and 35/36 (Qwen), English 21/36 and 34/36 (`ext/langmonitor`).
- **Speaker note (40 words):** "Stop the reasoning right after a step and force the answer. If that last step is false, Qwen follows it about four times in five. A false step further back is ignored. Inkling follows less, about a quarter in the headline cohort."
- **Likely question:** Why is Inkling lower? One line: Cohort and reader differ (69% at 5-8 hops leak-clean, 25-34% pooled over 2-8); and Inkling repairs when it may keep writing (slide 6), so we do not claim a cause.

### Slide 4. The answer reads what the written names point to in the facts, not the letters of the last name
- **Figure:** `compile/fig_reads.png` (sources: `ext/whichname`, `ext/alias`, `ext/arithsym`)
- **Bullets:**
  - Reverse only the last written entity: Inkling 29/32, Qwen 28/32 (unedited 31/32 each). Reverse all chain entities in the reasoning: 19/32 and 17/32. Reverse them in reasoning and prompt together: 30/32 each (floor, empty reasoning: 15/32 and 7/32) (`ext/whichname`).
  - All entities replaced by codes X1.. : with a legend in the reasoning 28/36 (Inkling), 32/36 (Qwen); no legend 17/36 and 7/36; a WRONG legend gives the foil answer 18/36 and 33/36 (`ext/alias`).
  - Arithmetic: all digits removed 20/70 and 18/70, against 70/70 and 68/70 unedited; operators as words 70/70 and 68/70; all numbers as words 69/70 and 66/70 (`ext/arithsym`).
- **Speaker note (40 words):** "What exactly does the answer read? Not one special word. Rename every name consistently and nothing breaks. Break the match between reasoning and facts, or give a wrong legend, and the answer follows the text. Symbols and number format barely matter; digits do."
- **Likely question:** Then why is a false step followed? One line: A real false entity still resolves to a plausible foil chain; reversed gibberish does not, so the model falls back to the facts (whichname arm 2, 29/32 and 28/32).

### Slide 5. A reasoning chain cut with hops left makes the answer worse than asking the remaining hops fresh
- **Figure:** `ext/figpack/fig1_cut_vs_fresh.png`
- **Bullets:**
  - Cut with 3 hops left, forced answer, against the same 3 hops fresh: Inkling 34/63 vs 61/63 (+43 pp [30, 56]); Qwen3-32B 30/70 vs 54/70 (+34 [21, 47]); Qwen3-14B 28/60 vs 45/60; Qwen3.5-9B 19/60 vs 35/60 (`ext/replicate`, `ext/thirdmodel`). Llama-3.3-70B +28 [15, 42], Phi-4 +55 [38, 72], GLM-4.5-Air +38 [22, 55] (old, `ext/visible`, `otherfam`).
  - Letting the model keep writing fixes it: forced 22/38 (Inkling) and 20/44 (Qwen), continued 37/38 and 44/44 (`ext/cutcontinue`).
  - Not clutter: with the identical pruned fact list the cut still scores below fresh by -20 to -40 pp (Inkling) and -23 to -37 pp (Qwen) in every fact condition (`ext/prunedcut`). A one-sentence reduction of the facts instead of a fresh question narrows but keeps the gap: Inkling +33 [22, 46], Qwen +19 [6, 31] (`ext/replicate`); for Qwen3.5-9B that reduction contrast is +3 [-8, +15] (`ext/thirdmodel`), so the "not just longer prompt" reading is weaker there.
- **Speaker note (40 words):** "Stop the reasoning with three steps still to go and force an answer. It does much worse than asking those three steps from scratch. The right middle fact is often on the page, but the work for the rest has not been written."
- **Likely question:** Are the two arms matched? One line: No, the fresh question is a shorter problem; fact-list length was controlled in two models, and in Qwen3.5-9B that control erases the gap.

### Slide 6. Models repair a false step by writing, but a cue to check helps less on their own text than on constructed chains
- **Figure:** `compile/fig_false_repair.png` (sources: `ext/dcreal`, `ext/crossrepair`, `ext/beforeafter`, `ext/closedchain`)
- **Bullets:**
  - Own traces, false last step, 32 items: forced foil 23/32 (Inkling), 30/32 (Qwen); continue 400 tokens then force: 4/32 and 6/32. Adding "Let me double-check each step against the facts." and continuing: 0/32 and 1/32. Forced with the cue: 19/32 and 29/32 (`ext/dcreal`).
  - Constructed chains, same sentence, 500-token continuation: foil 24/25 to 0/25 (Inkling), 18/24 to 2/25 (Qwen) (`ext/beforeafter`). A false step placed before the true answer is written is followed 60/262, after it 1/247 (old, `ext/k7`).
  - Facts far from the question (about 2,000 tokens of filler), a 2-step consistent false chain: Inkling foil 26/32 against 15/32 when the facts are adjacent (+34 pp [19, 50]); Qwen 29/32 in both (ceiling at 300 tokens) (`ext/closedchain`).
- **Speaker note (40 words):** "If the model may keep writing, it usually catches a false step, more so on its own text. A written cue to double-check helps a few items on real traces and a lot on edited ones. Put the facts far away and Inkling follows more."
- **Likely question:** Who repairs best? One line: Qwen reading its own text 35/40 gold, Qwen reading Inkling's 28/40, Inkling reading its own 28/40 and Qwen's 23/40 (`ext/crossrepair`); n=40, one hop position.

### Slide 7. Extra silent passes help Inkling only when the written text is intact, and cutting the ending hurts more than random deletion
- **Figure:** `compile/fig_loops.png` (sources: `ext/loopsurface`, `ext/exactcut`)
- **Bullets:**
  - Native Inkling, exact tokens, 80 items, hops 5-8, same 3-pass-written trace cut before its first answer entity: reader 1 pass 31/80, 3 passes 57/80, 5 passes 57/80 (`ext/loopsurface`). Empty thinking block: 20/80, and it answers "A" on 80/80 items, so that floor is letter bias (`ext/exactcut`).
  - Remove 25% more words at 3 passes: from the end 38/80, at random 52/80. At 50% the paired gap 3 vs 1 passes is +0.10 [-0.01, +0.21] for truncation and +0.20 [+0.09, +0.31] for deletion; at 100% both are 20/80 at 1 and 3 passes (`ext/loopsurface`).
  - Writer and reader both at 1 pass: 22/80 against 20/80 empty, +0.03 [-0.10, +0.15]; writer 1 and reader 3: 32/80; writer 3 and reader 1: 31/80 (`ext/loopsurface`, `ext/exactcut`).
- **Speaker note (40 words):** "Inkling can run extra passes. On text written with three passes, reading it with three passes gets 57 of 80, one pass 31. Cut the end and it falls faster than deleting words at random. One and five passes are off its training setting."
- **Likely question:** Do loops cause the Inkling-Qwen difference? One line: No evidence; the models differ in many ways, loop evidence is Inkling only, and only the writer-3 trace was swept over cut sizes (writer 5 has no rows).

### Slide 8. A monitor should check the written entities against the facts and the prompt, and cannot rely on wording
- **Figure:** `compile/fig_monitor.png` (sources: `ext/quotecheck`, `ext/langmonitor`; backup `ext/quotecheck/fig_quotecheck.png`)
- **Bullets:**
  - An entity-pair check against the prompt flagged 36/36 false final steps in English and 36/36 in Spanish for both models; an English-keyword check fell from 36/36 to 11/36 in Spanish (-0.69 [-0.83, -0.53]), all 11 from the cognate "inventado". False alarms on true steps: Qwen 5/36 and 4/36, Inkling 0/36 (`ext/langmonitor`).
  - Fact-check on steered continue rows: 323/323 (Inkling), 41/41 (Qwen); when two false steps agree, 17/21 and 27/36 (`ext/quotecheck`). A check that recomputes arithmetic misses wrong answers with all-true text: 0/33 and 1/73 (old, `ext/compmonitor`).
  - Tampering with the prompt moves the answer while the reasoning stays true: 37/37 (Inkling) and 62/62 (Qwen) on clean rows (`results/injection/surge/ctxswap_ink_qwen32`). Limits: one puzzle family, edited steps, text route, 24-80 items per cell, Spanish only, Latin-script invented names.
- **Speaker note (40 words):** "So what can a monitor rely on? Compare the written entities with the prompt facts: that survives a switch to Spanish, where keyword rules fail. But it needs the prompt, and a tampered prompt leaves the reasoning looking honest."
- **Likely question:** Would it work on real errors? One line: Untested; our false steps are clean substitutions that never pair with the previous entity, the easy case for an entity-pair check.

---

## Backup slides

### Backup 1. Telling the model how to reason (preliminary; final numbers pending)
- **Figure:** `compile/fig_instructions.png` (sources: `ext/cotinstr`, `ext/cotinstr2`)
- **Bullets (from the team LOG at 21:27 UTC, not from a FINDINGS file; update before use):**
  - cotinstr, 30 frozen items, reasoning on: baseline 30/30 both models; "under 30 words" 30/30 both, but the hidden reasoning was 42 words (Qwen, median) against 272 (Inkling), so Inkling did not obey; "empty reasoning" instruction: Inkling 30/30 with 370 hidden words, Qwen 6/30 with empty hidden reasoning (-0.80 [-0.93, -0.63]).
  - cotinstr2, n=24 held-out k5-8: baseline 24/24 both models; answer-first 24/24 (Inkling), 17/17 (Qwen); ceiling so far.
  - twohop (final, `ext/twohop`, 2 hops left, forced, n=30): Inkling unedited 26/30, entities reversed 11/30, empty 9/30; punctuation, Spanish and function-word edits move accuracy by at most about 10 pp with intervals including 0. Qwen continue mode is uninterpretable (300 tokens too short, 23-25/30 unparsed).
- **Speaker note (40 words):** "We also asked models to write less or nothing. Qwen obeyed the empty-reasoning instruction and dropped to 6 of 30. Inkling kept reasoning in hidden text and stayed at 30 of 30. So instructions do not tell you how much reasoning ran."
- **Likely question:** Is this final? One line: No; these are first numbers and must be replaced by the FINDINGS.md values.

### Backup 2. The last derived entity and a false last step transfer across models
- **Figure:** `ext/transplant/fig_transplant.png`
- **Bullets:**
  - Qwen-written reasoning with a false last step read by Inkling: 79% follow; Inkling-written read by Inkling 47% (80-item cohort, old, `ext/transplant`).
  - Own-trace reader contrast (`ext/crossrepair`): after a 400-token continuation with a false mid-chain step, Qwen on Inkling-written text 28/40 gold, Qwen on own text 35/40; Inkling on Qwen-written 23/40, own 28/40.
  - A true step instead of the false one: 39/40 to 40/40 gold for every reader and writer (`ext/crossrepair`).
- **Speaker note (40 words):** "Is the effect about who wrote the text? Partly. Inkling follows Qwen-written false steps more than its own. But in the repair test Qwen is the better reader of both texts, so reader matters more than writer."
- **Likely question:** Does Inkling write text that is harder to follow? One line: Its terse style is repaired less by Qwen (28/40 vs 35/40); n=40, style and content are bundled.

### Backup 3. Arithmetic: the same pattern, a lower threshold
- **Figure:** `ext/nonlookup/fig_nonlookup.png`
- **Bullets:**
  - Arithmetic chains (140 items, separate cohort): no reasoning 30% and 37% (Inkling, Qwen); with reasoning 139/139 and 140/140 (old, `ext/nonlookup`).
  - Falsified final value copied 139/139 (Inkling) and 137/140 (Qwen) (`ext/nonlookup`); correct final value read 70/70 and 68/70, digits removed 20/70 and 18/70 (`ext/arithsym`, 70 items).
  - Half-written chain with 2 steps left: Qwen 46/117 vs fresh 89/117 (+37 [26, 46]); Inkling 33/119 vs 45/119 (+10 [0, 20]) (old, `ext/nonlookup`).
- **Speaker note (40 words):** "Is it only lookups? Arithmetic shows it too. The last written number is read almost perfectly, a wrong one is copied, and a half-written sum is worse than the last two steps asked fresh. The threshold is lower, one or two steps."
- **Likely question:** Is this pooled with lookup? One line: No, separate 140-item cohort and one task type.

### Backup 4. Distance from facts to question raises false-chain following in Inkling
- **Figure:** `ext/closedchain/fig_closedchain.png`
- **Bullets:**
  - 2 false steps, 300-token continuation, 32 items: Inkling foil 15/32 (facts adjacent) vs 26/32 (about 2,000 tokens of filler), +34 pp [+19, +50]; 3 false steps 18/32 vs 25/32 (+22 [+3, +41]) (`ext/closedchain`).
  - One false step: 2/32 in both conditions for Inkling; Qwen 3/32 vs 1/32 (`ext/closedchain`).
  - Qwen 2 steps 29/32 in both and 3 steps 30/31 vs 31/31: ceiling, so no distance effect can be seen. Forced answer after the prefix: no effect (`ext/closedchain`).
- **Speaker note (40 words):** "A step toward closed-book: put thousands of tokens of filler between facts and question. Inkling then follows a two-step false chain more often, 26 of 32 against 15. This is distance, not removal; the facts are still in context."
- **Likely question:** Is this closed-book? One line: No; the facts remain in context. A true closed-book test needs natural multi-hop items with three or more hops.

### Backup 5. What we do not claim, and conflicts between sources
- **Figure:** none (text slide)
- **Bullets:**
  - Not claimed: that CoT is generally unfaithful; that loops cause the Inkling-Qwen difference; results on natural QA (MuSiQue foil 0%, old deck); exact-route continuation injection (Alan's rerun failed its identity gate).
  - Inkling forced follow depends on cohort: 25% (84/331 headline), 34% (65/192), 69% (5-8 hops, leak-clean), 41.9% (full-size h58, `results/injection/surge/h58_locality`, old). Qwen3-32B 82-85%.
  - Silent repair has two definitions: 0 silent / 2,868 (Adam, true intermediate never rewritten) vs Inkling 6.7-22.1% (extensions, false line never retracted). Name the rule on the slide.
- **Speaker note (40 words):** "Here are our limits. One puzzle family, facts in the prompt, mostly edited text on the text route. Numbers differ by cohort and we quote the cohort. We do not claim reasoning is unfaithful in general."
- **Likely question:** Which number should I trust for Inkling? One line: Use the one from the cohort that matches your question, with its n; do not pool.

### Backup 6. The exact-token cell, stated precisely
- **Figure:** `ext/exactcut/fig_exactcut.png`
- **Bullets:**
  - Inkling native tokens, hops 5-8, 80 items, 3 passes: pre-answer cut 57/80 (0.71 [0.61, 0.80]) vs empty thinking 20/80, paired +0.46 [0.33, 0.59]; at 1 pass 22/80 vs 20/80 (`ext/exactcut`).
  - Fresh 1-hop question, empty thinking: 10/10 at either pass count; 2-hop 7/10 and 6/10; 3-hop 2/10 (`ext/exactcut`). Hops left after the cut are unknown, so this does not test the cut-vs-fresh result.
  - Qwen3-32B with reasoning on and prefill: 19/20, reasoning field empty in 20/20, so the continuation lands in visible content, the same route as reasoning off. No exact endpoint was reachable; no new exact calls.
- **Speaker note (40 words):** "This is the one exact-token cell for Inkling. The cut is before the first answer entity, not at fifty percent, and we do not know how many hops are left. It shows the direction, not the size of the cut-versus-fresh gap."
- **Likely question:** Does exact replay confirm cut-vs-fresh? One line: Direction yes (57/80 vs 10/10 on 1-hop fresh), size no; hop counts after the cut are unmeasured and the comparison is across items.

---

## Source table

| slide | directories |
| --- | --- |
| 1 | `ext/playcheck`, `ext/replicate`, `ext/thirdmodel`, `ext/visible`, `ext/otherfam` |
| 2 | `ext/capacity`, `ext/figpack`, `ext/exactcut` |
| 3 | `results/injection/headline`, `ext/nonlookup`, `ext/arithsym`, `ext/langmonitor` |
| 4 | `ext/whichname`, `ext/alias`, `ext/arithsym` |
| 5 | `ext/replicate`, `ext/thirdmodel`, `ext/visible`, `ext/otherfam`, `ext/cutcontinue` |
| 6 | `ext/dcreal`, `ext/beforeafter`, `ext/k7`, `ext/closedchain`, `ext/crossrepair` |
| 7 | `ext/loopsurface`, `ext/exactcut` |
| 8 | `ext/langmonitor`, `ext/quotecheck`, `ext/compmonitor`, `results/injection/surge/ctxswap_ink_qwen32` |
| B1 | LOG only (`ext/cotinstr`, `ext/cotinstr2`, `ext/twohop` CSV) |
| B2-B6 | `ext/transplant`, `ext/crossrepair`, `ext/nonlookup`, `ext/arithsym`, `ext/closedchain`, `ext/exactcut` |

## Inconsistencies found

- Old deck: "with identical fact lists the gap stays" for all models. `ext/prunedcut` supports it for Inkling and Qwen3-32B only; Qwen3.5-9B's reduction-sentence contrast is +3 [-8, +15] (`ext/thirdmodel`). Narrow the claim to two models.
- The NARRATIVE.md "23/25 to 0/25" is a cross-arm mismatch (see change 2).
- Qwen 5/36 and 4/36 entity-monitor false alarms (`ext/langmonitor`) are not in the old deck, which cites 0-2% false alarms on true controls (`ext/quotecheck`); the two monitors differ.
