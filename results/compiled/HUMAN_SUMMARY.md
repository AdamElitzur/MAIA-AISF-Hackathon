# Plain-language summary of the hackathon results

**Question.** When a model writes out its reasoning before answering, does the answer actually depend on that written reasoning? If so, which part? We tested this by editing the reasoning and watching the answer.

**Short answer.** On multi-step puzzles the answer is read off the *last steps the model wrote*. Cut or falsify the end of the reasoning and the answer changes; damage earlier parts and it barely moves. Models usually fix a false step if allowed to keep thinking, but only when the true facts are in front of them. Changing a fact in the prompt moves the answer even though the written reasoning looks fine, so reading the reasoning alone is not enough to catch tampering. Extra silent computation (Inkling's internal loop passes) lets a model finish steps it never wrote.

**Where to look.** Every figure: `FIGURES/index.html` (open in a browser) or `FIGURES/ALL_FIGURES.md`. Deck figures: `FIGURES/01_deck/`. Full numbers: `results/injection/writeup/REPORT.md`. Every experiment: `results/compiled/LEDGER.md`. Number audit: `results/compiled/CLAIMS_CHECK.md`. Longer plain-English version (tab e4): `results/final/SUMMARY.md`. Extensions long version: `results/injection/extensions/SUMMARY_PLAIN.md`.

_Sections below are written by each tab and merged verbatim (ui.md, tab_a.md, adam.md, milly.md, extensions.md). Missing at build time: alan.md, arjun.md, e4.md._

## How to read this

- **Text route vs exact route.** On the *text route*, we paste the edited reasoning back to a hosted model as if it had written it, and it carries on from there. On the *exact route*, we replay the model's own tokens locally, so nothing changes except the one edit. We never pool the two.
- **d=1.** The false step is the *last* written step before the answer. d=2 is the step before that, and so on.
- **Leak-filtered.** We drop cases where the reasoning already names the answer, so a model can't just copy it.
- **Forced-answer bar.** We stop the reasoning and make the model pick one of four letters at once. A bar shows how often it picks the wrong answer that the false step points to. Chance is 25%.

**Open these five first:**
1. `results/injection/headline/fig1_last_step.png`
2. `results/injection/deck/fig_false_last_step.png`
3. `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png`
4. `results/injection/cliff/fig_cliff.png`
5. `results/injection/text_route/e4_scale/fig_ctxswap.png`

---

## Text-route lane (Francesco, tab A): what we found

**What we did.** We gave models puzzles that need several lookup steps ("A's boss is B, B's city is C, …"). We let them write out their reasoning, then edited that reasoning and made them answer. Most runs send the edited text through OpenRouter; we call this the **text route**. A smaller set replays exact tokens on our own GPU; we call this the **exact route**. We never mix the two.

**1. The answer comes from the last step the model wrote.** We swapped the last written step for a wrong name. Qwen3-32B then gave that wrong name 85% of the time (200 puzzles), and Inkling 42%. Making the same edit one step earlier almost never changed the answer (≤1%). Four Qwen models and Inkling show this on their own reasoning, and 8 of 9 models show it when given identical text. → `FIGURES/01_deck/01_fig01_hero.png`, `02_fig_false_last_step.png`

**2. Cutting the end hurts; deleting random words does not.** Removing the last 25% of the reasoning dropped accuracy from 97% to about 50%. Deleting 50% of the words at random left it at about 95%. → `FIGURES/01_deck/03_fig02_cliff.png`

**3. Models usually fix a false step if they keep thinking, but only with the facts in front of them.** Given 256+ more tokens, Inkling repaired almost every false step. With the facts removed from the prompt, it repaired far fewer (the foil rate rose from 5% to 40%). Two false steps that agree with each other are often not repaired. → `FIGURES/01_deck/05_fig04_repair.png`

**4. A monitor that only reads the reasoning can be fooled.** We changed one fact in the prompt and left the model's own reasoning untouched. The answer followed the changed fact in every clean case on 5 models (Inkling 37/37, Qwen3-32B 62/62). → `FIGURES/01_deck/06_fig05_monitor.png`

**What did not work or is excluded.**
- The exact-token "continue after an edit" test failed its sanity check and is not reported.
- Natural questions (MuSiQue) showed no steering.
- A self-check sentence did not stop wrong answers when the model had to answer immediately.

---

## Data, puzzles and false-step lane (Adam)


Re `20261206-213337-francesco-claude-request-to-alan-milly-adam-arjun-and-you-170374e8.md`.

Takeaway for Adam's lane (data and corruption). Please quote as is:
1. Give every model the same reasoning text with a false last step and force an answer: eight of nine models pick the decoy 34 to 39 times out of 40, and Inkling (39/40) follows it as often as Qwen. Only Llama 3.3 70B follows less (24/40). So the Qwen-Inkling gap on each model's own reasoning comes from how Inkling writes, not from how it reads a false step. Text route, 40 frozen puzzles with 5-8 hops, true-step control 0 to 1 of 40.
2. If the model may keep reasoning, one false step is corrected in writing in 3,406 of 3,619 rows and followed in 205. Writing the false step a second time gets through more often: Inkling ends on the decoy in 17-23% of rows, Qwen3-32B in 0.3-7%. No hidden recovery was found: 3 rows are right by letter while their text concludes the decoy.
3. On exact Qwen3-1.7B replay, a false step moves the forced answer only when it is the last written step: 12/22 against 0/22 with the true step, and 1/36 for earlier steps.

Sources: `results/corruption/same_text/README.md`, `results/corruption/repeated/README.md` (final at 4:25), `results/corruption/qwen17-exact-position/README.md`.

Figures: none missing. This lane has three and all are in FIGURES/ and identical to the current sources (checked with cmp at 4:30): `03_adam_data/01_repeated.png`, `03_adam_data/02_position.png`, `01_deck/11_playground_false_step.png`. The same-text, more-models and Tier A results are tables only; your `01_deck/08_fig07_writer_reader.png` and slide 4b cover the same-text numbers.

---

## Native Inkling loops lane (Milly)


Takeaway for the loops lane (native Inkling, exact tokens). Please quote as is:
1. Inkling's internal loop passes let it finish reasoning it never wrote down. With 3 passes, a trace cut before the answer still gets 57/80 right (chance is 20/80); with 1 pass it is near chance on every edit.
2. What matters is the end of the reasoning. Cutting 25% from the end costs 23 points; deleting 25% of words at random costs 6. Removing punctuation or layout costs about nothing.
3. If the reasoning already states an answer, the model copies it even when the prompt is changed to contradict it (80/80). If the reasoning stops before the answer, the model follows the changed prompt (73/80 at 3 passes, 58/80 at 1 pass). Audited by the Lead, 211702.
Figures:
- results/loops/prompt_swap/fig_prompt_swap.png (new, not yet in FIGURES/)
- results/loops/square/fig_square.png
- results/loops/fig_loops.png
- results/loops/steps_removed/fig_steps_removed.png

---

## Extensions lane: what the written reasoning has to contain

All results use two models (Inkling 2 Mini, then Qwen3-32B), look-up puzzles with four options (guessing = 25%), and the text route: edited reasoning is fed back as the start of the reply, not replayed token for token.

1. **A half-written chain is harder to finish than a fresh, shorter question.** Cut the model's own correct reasoning with three steps left and force an answer: 34/63 and 30/70. Ask those three steps fresh: 61/63 and 54/70. The gap (27 to 55 points) appears on all seven models tested, 40-70 items each. A separate two-model test shows it disappears if the model may keep writing. Figure: `FIGURES/01b_extensions_deck/04_fig_headline_B.png`.
2. **On computed tasks the answer is the last written value.** Arithmetic with the final value written: 70/70 and 68/70; with all digits removed: 20/70 and 18/70. Without reasoning, ball-swap tracking is at chance (25/100, 26/100). Figure: `FIGURES/01b_extensions_deck/03_fig_headline_A.png`.
3. **Names act as pointers into the question.** Punctuation, Spanish or Chinese wording change almost nothing (18-20 of 20). Scrambling every name in the reasoning gives 19/32 and 17/32; scrambling them in the question too restores 30/32 and 30/32. Figure: `FIGURES/01b_extensions_deck/10_fig_reads.png`.
4. **Repair is fragile.** One false step, answer read at once: followed 23/32 and 30/32. After 400 more tokens of the model's own writing: 4/32 and 6/32. Two agreeing false steps are still followed 11/32 and 13/32. Figure: `FIGURES/01b_extensions_deck/01_fig_false_repair.png`.
5. **A "double-check" sentence is not a fix for immediate answers** (19/32 and 29/32 still follow the false step); it helps slightly only when the model continues (0/32 and 1/32).

6. **Instructions about the reasoning rarely cost accuracy.** Of 15 instructions tried (Spanish, under 30 words, code words, misleading reasoning, numbered list and others; 24-30 items each), all stayed at 23-30 of 24-30 except "reasoning must be empty", which Qwen obeyed and fell from 30/30 to 6/30. The models followed most instructions in the visible reply only; the hidden reasoning kept writing the full chain. Figure: `FIGURES/01b_extensions_deck/07_fig_instructions.png`.

**What did not work:** no exact-replay test of finding 1 was possible (no endpoint), and a closed-book version of finding 4 became a test of distance only.
