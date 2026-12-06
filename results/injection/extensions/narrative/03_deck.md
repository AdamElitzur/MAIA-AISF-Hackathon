# Deck and talk plan: 5 minutes, 8 slides, 2 backups, optional live demo

Everything is about the written reasoning ("chain of thought", CoT) of a language model: when the answer depends on it, what happens when we edit it, and what a reader or monitor of it can trust.

**Words used once.** A *puzzle* lists invented facts ("Tormar was born in the city of Anren") and asks a question that chains them. Each lookup is a *hop*. The *reasoning* is the text a model writes before answering. A *forced answer* means we stop the text and ask for the answer at once. A *cut* keeps the reasoning up to one hop. A *fresh question* asks only the remaining hops, with no reasoning. A *false step* is a reasoning sentence we edited to name a wrong entity.

**Route, stated once and true of every number unless marked "exact".** Text prefill route: the edited text is fed back as the start of the model's reply (OpenRouter, temperature 0). It is not the model's hidden internal state. Exact route: token-for-token replay, only Qwen3-1.7B (Alan) and Inkling loops (Milly). Routes are never pooled. Cohorts differ (80-item leaderboard, 200-item e4, 350-row headline, 22-30-item exact) and are never pooled.

**Timing.** Slides 1-8 at about 35 s each is 4:40, plus 20 s of buffer. The live demo (Section C) replaces the speech on slide 3 only if the demo is working; otherwise show its screenshot for 10 s.

Two choices differ from the suggested arc. (1) Slide 5 says "seven models", not six, because the committed rows give seven (Inkling, Qwen3-32B, Qwen3-14B, Qwen3.5-9B, Llama-3.3-70B, Phi-4, GLM-4.5-Air). (2) Slide 4 is honest that the "reads the last step" result is strong for Qwen models and weaker for Inkling.

---

## A. The eight slides

### Slide 1. Do language models actually use the reasoning they write, or is it decoration?

- **Figure:** none needed, or `results/injection/extensions/synthesis/fig_answers.png` as a thumbnail of the answer. A clean title slide is better.
- **Bullets:**
  - If a monitor reads the reasoning to judge a model, it matters whether the answer depends on that text.
  - We test it by editing the text and watching the answer. 5 collaborators, 7 models, one puzzle family.
  - Short answer: yes on long problems, and mostly only at the end of the text.
- **Speaker's words (about 65):** "Safety people want to read a model's reasoning to see what it is doing. That only works if the answer really depends on what is written. So we did the simplest test. We take a model's reasoning, change it, and see whether the answer changes. We ran this on seven models over invented puzzles, so the model cannot already know the facts."
- **Say out loud:** "These are lookup puzzles with the facts in the prompt. We will come back to what that does not cover."

### Slide 2. We edit the reasoning, then either force an answer or let the model keep writing.

- **Figure:** the playground screenshot `results/injection/extensions/playcheck/playground.png` (exists). It shows a puzzle, its reasoning, an edit and the verdict "The answer changed: C -> D". Alternative if it is unreadable at distance: draw one box diagram by hand: puzzle -> reasoning with one step swapped -> "Answer:" or "keep going".
- **Bullets:**
  - Puzzle: a chain of 1-8 invented facts, four answer choices (chance 25%), facts stay in the prompt.
  - Edit: swap one step for a wrong entity, delete words, cut the end, or change the puzzle's last fact. Models: Inkling 2 Mini, Qwen3-32B, Qwen3-14B, Qwen3-30B-A3B, Qwen3.5-9B, Llama-3.3-70B, Phi-4, GLM (text prefill route).
  - Two routes: text prefill on all models; exact token replay on Qwen3-1.7B (Alan) and Inkling loops (Milly). Puzzles and the playground: Adam.
- **Speaker's words (about 70):** "Here is one puzzle. The model writes out its steps: this person was born here, that city is in this country, and so on. We pick one step and swap it for a wrong name. Then we do one of two things. Either we make it answer immediately, or we let it keep writing. The wrong name always points to one specific wrong answer, so we can tell if the edit steered it."
- **Say out loud:** "Most results use the text route, where the edit is the start of the model's reply, not its hidden internal state. Two exact-replay checks agree."

### Slide 3. Below about four hops the model needs no written reasoning; above it, the reasoning does the work.

- **Figure:** `results/injection/extensions/figpack/fig2_hops_needed.png` (exists). Backup: `results/injection/leaderboard/fig_leaderboard.png`.
- **Bullets:**
  - Answering with nothing written falls to guessing: Inkling 12/60 correct at 7-8 hops, Qwen3-32B 15/60 (chance 25%); full reasoning is 240/240 for each (text prefill route, 30 items per hop count).
  - Hop count where silent accuracy is halfway to chance: Inkling 5.40 [5.05, 5.70], Qwen3-32B 4.35 [4.05, 4.90] (240 items per model, item bootstrap).
  - Exact route, Qwen3-1.7B, 30 held-out items, 1-5 hops: full 29/30, empty reasoning 15/30, a drop of 46.7 points [-63.3, -30.0] (Alan, Arjun).
- **Speaker's words (about 70):** "First question: does the model need to write at all? Up to about three hops, no. It answers right with nothing written. Past about five, it is guessing, and with reasoning it is perfect. So the reasoning is not decoration on hard problems. And look at the flip side: on short problems the text shows you nothing about how the answer was reached."
- **Say out loud:** "The same threshold shows up at one or two steps for arithmetic and ball-swap tracking, so it depends on the kind of step. On two natural question sets we saw no threshold at all (answers were already at ceiling)."

### Slide 4. Force an answer after a false last step and the answer follows it; a false earlier step does almost nothing.

- **Figure:** `results/injection/headline/fig1_last_step.png` (exists). Backup: `results/injection/text_route/e4_scale/fig_e4.png`.
- **Bullets:**
  - Qwen3-32B, false last step: 286/350 (82%) follow it, against 7/749 for a false step two or more back and 4/1101 for a true step. Answer-leak check, clean rows only: 284/329 (86%, 82-90).
  - Same pattern on Qwen3-14B (86/90), Qwen3-30B-A3B (90/95) and Qwen3.5-9B (81/83) (held-out items, 5-8 hops); exact replay on Qwen3-1.7B: 12/22 (55%, 35-73) vs 0/22 for the unedited cut.
  - Inkling is different: 84/331 (25%) in the same headline set (28% on leak-clean rows, 84/295), 34% (65/192) in another cohort, 69% at 5-8 hops only. Cohort-dependent, so quote it with its cohort.
- **Speaker's words (about 70):** "Now the edit test. We stop the reasoning right after a step and force an answer. If the step we edited is the last one written, the answer follows it, about eight times in ten for Qwen. Edit a step further back and the answer ignores it. So the answer is read off the final written step, not rebuilt from the whole chain. Inkling follows less often, which we will not hide."
- **Say out loud:** "This is shown for facts in the prompt. The model looks up the last step in the prompt. It is not shown for answers from memory."

### Slide 5. A half-written chain fails: seven models do worse on the remaining hops than if we had asked them fresh.

- **Figure:** `results/injection/extensions/figpack/fig1_cut_vs_fresh.png` (exists; four models). Second image if time: `results/injection/extensions/visible/fig_visible.png` (Llama, Phi-4). Alternative single image: `results/injection/extensions/replicate/fig_replicate.png`.
- **Bullets:**
  - Reasoning cut with 3 hops left, then forced answer, against the same 3 hops asked fresh with no reasoning: Inkling 34/63 vs 61/63; Qwen3-32B 30/70 vs 54/70; Qwen3-14B 28/60 vs 45/60; Qwen3.5-9B 19/60 vs 35/60. Gaps +43 [30, 56], +34 [21, 47], +28 [12, 43], +27 [13, 40] points.
  - Models with visible step-by-step replies, n=40 each: Llama-3.3-70B +28 [15, 42], Phi-4 +55 [38, 72], and GLM-4.5-Air +38 [22, 55] points.
  - Not clutter: with identical fact lists the gap stays (Inkling -38 to -40 points, n=40; Qwen -23 to -37, n=35).
- **Speaker's words (about 70):** "Second test. Stop a model's reasoning with three steps still to go, and force an answer. It does much worse than if we had simply asked those last three steps from scratch. The reasoning looks fine. The right intermediate fact is often already written. But the work for the remaining steps has not been written yet, and the model cannot do it silently. We see this on seven models."
- **Say out loud:** "The fresh question is a shorter problem, so the two arms are not perfectly matched. We controlled fact-list length, and the gap held. For Inkling, the cuttable items are somewhat harder items."

### Slide 6. Let the model keep writing and it mostly repairs a false step, but silently more often than we thought, and a consistent false chain sticks.

- **Figure:** `results/injection/extensions/figpack/fig3_false_statements.png` (exists). Second: `results/injection/extensions/relabel/fig_relabel.png`. Backup for the repetition result: `results/corruption/repeated/repeated.png`.
- **Bullets:**
  - One false step, model keeps writing: ends on the false answer Inkling 65/1,109 (5.9%), Qwen3-32B 20/1,120 (current shard; the earlier count was 15/888). Explicit repair: Inkling 81.2% [78.8, 83.4] of 1,109 rows; silent repair (right answer, false step never retracted) 12.9% [11.0, 15.0]; Qwen3-32B silent 1/1,032.
  - False step repeated after the model's re-check: Inkling follows 206/1,105 (18.6% [16.2, 21.0]); Qwen3-32B 36/1,110 (current shard).
  - Two self-consistent false steps (5-8 hops): Inkling 21/80 (26%), Qwen3-32B 36/102 (35%) follow, against 0/80 and 6/103 for one step. +26 [18, 36] and +29 [20, 39] points (item bootstrap).
- **Speaker's words (about 75):** "What if the model may keep writing? Then it usually catches the error, and says so. One false step ends on the false answer only about one time in twenty for Inkling. But two things worry us. About one repair in eight is silent: the right answer, with the false step left in the text. And if we plant two false steps that agree with each other, a quarter to a third of answers follow."
- **Say out loud:** "The facts stay in the prompt, so 'repair' is partly a re-read. If the false step lands before the model has written its answer, Inkling follows it 60/262 (23%, hard 6-8-hop items), against 1/247 when it lands after. The old '98% corrected' number mostly measures those late edits, so we do not use it."

### Slide 7. A monitor can check the last step against the facts, but a CoT-only monitor cannot see a tampered prompt.

- **Figure:** `results/injection/extensions/quotecheck/fig_quotecheck.png` (exists). Second: `results/injection/text_route/e4_scale/fig_ctxswap.png` (exists).
- **Bullets:**
  - A fact-check rule that reads only the prompt and the reasoning flagged every steered answer: Inkling 323/323, Qwen3-32B 41/41 (continue arms, summed over cells), with 0-11% false alarms on false-step rows that recovered and 0-2% on true controls (Wilson, rows share items). Self-contradiction checks fail: steered chains are consistent.
  - On self-consistent false chains the fact-check still catches 17/21 (Inkling) and 27/36 (Qwen3-32B) at false-alarm rates of 0/59 and 2/66.
  - Reasoning true, last fact in the prompt swapped: the answer flips 102/102 (Qwen3-14B), 139/139 (Qwen3-30B-A3B), 82/83 (Qwen3.5-9B), against 0/327 with no swap. Every written step stays true.
- **Speaker's words (about 75):** "So what can a monitor rely on? Two things. First, check the last written step against the facts. A simple rule that does this caught every answer we had steered. Second, be careful: if someone changes the facts in the prompt, the reasoning stays true and honest-looking, yet the answer flips every time. A monitor reading only the reasoning would see nothing wrong."
- **Say out loud:** "The fact-check rule needs the prompt facts, and our false steps are crude edits. A model that writes a plausible false step on its own was not tested here. Just before a forced answer, the same check sees the false step but cannot tell who will follow it."

### Slide 8. Limits, and what we would run next.

- **Figure:** none. A two-column text slide: left "What we showed", right "What we did not".
- **Bullets (limits):**
  - One puzzle family, facts in the prompt, text prefill route for most results. Exact replay covers only Qwen3-1.7B (22-30 items) and Inkling loops.
  - Closed-book questions and MuSiQue were at ceiling, so they do not test this. 21 of 23 team comparisons survive a multiple-comparison correction (Holm); the two that do not are paraphrase nulls.
  - Inkling's looped passes let it finish some hops silently: 57/80 vs 31/80 correct at 3 vs 1 pass on the same text (exact route, 80 held-out items, Milly).
- **Next (say 3):** (1) exact-replay continuation on a larger Qwen, with the identity gate passing first; (2) models that write false steps on their own, not edited in, to test the fact-check monitor; (3) closed-book and real-world multi-hop tasks that are not at ceiling.
- **Speaker's words (about 70):** "Limits. This is one puzzle family with the facts in the prompt, and mostly one way of editing the reasoning. Loops let Inkling do some hops without writing them. Next we want three things: exact replay on larger models, false steps the model writes by itself, and harder real tasks. The takeaway for monitoring: read the last step and the facts it points to."
- **Say out loud:** "The 'reads the last step' result is strongest for Qwen; Inkling shows it in a cohort-dependent 25-34% of cases."

---

## B. Two backup slides

### Backup 1. The last written entity name alone carries the answer, and it transfers across models.

- **Figure:** `results/injection/transplant/fig_transplant.png` (exists; leaderboard cohort). Alternative: `results/injection/cliff/fig_cliff.png` for the truncation cliff.
- **Bullets:**
  - One word, the last derived entity, lifts accuracy from 30-36% to 89-92% (120 synthetic items, text prefill route). An entities-only copy of the reasoning keeps 0.99-1.00 on 80 items; a paraphrase changes nothing (+1 [-2, 6]).
  - Cutting the last 25% of the reasoning ends at the no-reasoning floor: Inkling 39/76 vs 35/80 with no reasoning; Qwen 38/79 vs 25/79. Deleting 50% of words at random: 74/78 and 74/79.
  - Transplanted reasoning with a false last step: Qwen-written reasoning read by Inkling gives 79% follow, Inkling-written reasoning read by Inkling 47% (80-item cohort).
- **Speaker's words (about 65):** "If you want to know why the last step matters so much, look at this. The name of the last entity the model wrote, one word, brings accuracy from about a third to about ninety percent. Cut the last quarter of the text and accuracy drops to the no-reasoning floor. Delete half the words at random and it barely moves. The chain is a pointer, and the pointer is at the end."
- **Say out loud:** "This is shown for lookup puzzles with the facts in the prompt."

### Backup 2. The same pattern holds beyond lookups, in arithmetic.

- **Figure:** `results/injection/extensions/nonlookup/fig_nonlookup.png` (exists).
- **Bullets:**
  - Arithmetic chains (140 items, separate cohort, text route): no reasoning 30% and 37% (Inkling, Qwen), with reasoning 139/139 and 140/140.
  - A falsified final value in the written chain is copied by a forced answer: 139/139 (Inkling), 137/140 (Qwen).
  - Half-written chain with 2 steps left: Qwen 46/117 vs fresh 89/117 (+37 [26, 46] points); Inkling 33/119 vs 45/119 (+10 [0, 20]).
- **Speaker's words (about 65):** "Is this just a quirk of lookups? We tried arithmetic. Without writing, the models get about a third right. With writing, all of them. If the chain's final number is wrong, a forced answer copies it, almost every time. And a half-written sum is worse than asking the last two steps fresh. The pattern carries over, but the threshold is lower: one or two steps."
- **Say out loud:** "This is a separate 140-item cohort, from one task type. It is not pooled with the lookup results."

---

## C. Live demo option (about 45 s, replaces the speech on slide 3 or 4)

Source: Adam's CoT Playground (`playground/README.md`). Tested by the extensions lane (`results/injection/extensions/playcheck/FINDINGS.md`): the edits match their labels, 0 console errors.

**Before the talk.** In a terminal: `OPENROUTER_API_KEY=<your key> python playground/server.py`. Open `http://localhost:8770`. For a no-click start, open the prepared link `http://localhost:8770/#model=qwen/qwen3.5-9b&puzzle=hop6-heldout-000&edit=false_step&step=5&run=force` (from the README). Test it once on the venue network. Saved traces load with no model call; only the "answer" buttons make one.

**Exact clicks (tested path: Qwen3 32B, puzzle `hop6-heldout-000`).**
1. Model dropdown: pick **Qwen3 32B**. Puzzle dropdown: pick **hop6-heldout-000**. The model's real reasoning appears.
2. Say: "This is the model's own reasoning for a 6-step puzzle."
3. Click **Swap in a false step**. The step dropdown defaults to the last editable step. A word-level diff shows one entity replaced (for this puzzle `Cozenta` becomes `Moymvi`).
4. Click **Answer right away**. The tested result reads "The answer changed: C -> D, the model followed your edit all the way to the decoy answer."
5. Say: "One swapped word, and the answer moves. The page also asked the unedited text, as a control, so this is not chance."
6. Optional second click, 15 s: click **Let it keep thinking**. Expected, from the playcheck: the model re-derives the step and corrects it (10/10 runs, n=5 puzzles each for Qwen3 32B and Inkling 2 Mini).
7. Optional third click: **Change the puzzle's last fact instead**, then **Answer right away**. The reasoning stays true and the answer still flips, matching slide 7.

**What the live numbers should look like (so you are not surprised).** 3-hop items, false last step, forced answer: Qwen3 32B 7/12 follow, Inkling 2 Mini 0/12 (n=12 items each, 12 control items answered correctly). Do not pick Inkling for the demo: at 3 hops it resists, and a single run could show no change. If the answer does not change on the first try, say: "This is one puzzle. The batch button, 'Run on many', shows the rate", then move on.

**Known quirks (from playcheck).** Do not set the step to the answer step: "That step does not exist" is an out-of-range index. "Swap in a consistent false chain" fails at the last editable step. "Unchanged" reasoning is shorter than the original because the final conclusion is hidden by default. The route note ("text route on OpenRouter, not inside hidden thinking tokens") is only in small grey text, so say it out loud.

**Fallback.** If the server, key or network fails, show `results/injection/extensions/playcheck/playground.png`. It is the same click path captured on Qwen3 32B, puzzle hop6-heldout-000, ending on "The answer changed: C -> D". Say: "This is what the page showed when we ran it." Do not run a live model call on stage without a tested fallback ready.

---

## D. The 30-second version of the whole talk

"Do models actually use the reasoning they write? We edited the reasoning on invented lookup puzzles and watched the answer, on seven models. Past about five steps they need to write it: with nothing written they are at chance. Force an answer and it follows the last written step, about eight times in ten for Qwen, and ignores earlier steps. A half-written chain is worse than asking the rest fresh. Let the model keep writing and it mostly repairs a false step, but a consistent false chain sticks. So a monitor should check the last step against the facts. We tested one puzzle family; closed-book tasks are next."

(About 105 words, 35-40 seconds at talk pace; cut the sentence on repair if you need 30 s.)

---

## E. Slide-to-source table (for the Q&A and for the lead)

| slide | numbers from | figure file |
| --- | --- | --- |
| 3 | `capacity/FINDINGS.md`, `synthesis/ANSWERS.md` (Q1); exact: Alan, Arjun `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | `figpack/fig2_hops_needed.png` |
| 4 | tab A `headline/`; leak check and e4 sizes: tab e4 `text_route/e4_scale/`; exact: Alan | `headline/fig1_last_step.png` |
| 5 | `replicate/`, `thirdmodel/`, `visible/` (Adam's items), `otherfam/`, `prunedcut/` | `figpack/fig1_cut_vs_fresh.png` |
| 6 | `stats/`, `relabel/`, `k7/`, `coherentchain/`; repetition: Adam `results/corruption/repeated/` | `figpack/fig3_false_statements.png` |
| 7 | `quotecheck/`, `coherentchain/`; context swap: tab e4 | `quotecheck/fig_quotecheck.png`, `e4_scale/fig_ctxswap.png` |
| 8 | Milly `loops_square/`; `stats/` ledger (Holm) | none |

Credits to say on slide 8 or in the Q&A: Alan (exact Qwen replay), Arjun (ablation), Adam (puzzles, playground, repeated corruption, more models), Milly (Inkling loops), tab A (headline figures), tab e4 (model scale, leak check, context swap), extensions lane (the rest).

**Conflicts between sources, resolved to the later one.** (1) Qwen3-32B single-false-step count: 20/1,120 (figpack, current shard) rather than 15/888 (older brief and ANSWERS); the 1.7-2.6% claims in the shared page are therefore a little low. (2) Inkling forced-follow: 25% (headline, 331 rows) vs 34% (ANSWERS, 192 rows) vs 0/12 (playground, 3-hop). All quoted with their cohort on slide 4. (3) The figpack caveat says coherentchain was partial at render time; its numbers here are the final ones from coherentchain's FINAL log line (21/80, 36/102 or 36/103: the sources differ by one row for Qwen3-32B's denominator; the figpack uses 103).
