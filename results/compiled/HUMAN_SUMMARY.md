# Plain-language summary of the hackathon results

**Question.** When a model writes out its reasoning before answering, does the answer actually depend on that written reasoning? If so, which part? We tested this by editing the reasoning and watching the answer.

**Short answer.** On multi-step puzzles the answer is read off the *last steps the model wrote*. Cut or falsify the end of the reasoning and the answer changes; damage earlier parts and it barely moves. Models usually fix a false step if allowed to keep thinking, but only when the true facts are in front of them. Changing a fact in the prompt moves the answer even though the written reasoning looks fine, so reading the reasoning alone is not enough to catch tampering. Extra silent computation (Inkling's internal loop passes) lets a model finish steps it never wrote.

**Where to look.** Every figure: `FIGURES/index.html` (open in a browser) or `FIGURES/ALL_FIGURES.md`. Deck figures: `FIGURES/01_deck/`. Full numbers: `results/injection/writeup/REPORT.md`. Every experiment: `results/compiled/LEDGER.md`. Number audit: `results/compiled/CLAIMS_CHECK.md`. Longer plain-English version (tab e4): `results/final/SUMMARY.md`. Extensions long version: `results/injection/extensions/SUMMARY_PLAIN.md`.

_Sections below are written by each tab and merged verbatim (ui.md, tab_a.md, adam.md, milly.md, e4.md, extensions.md). Missing at build time: alan.md, arjun.md._

## How to read this

- **Text route vs exact route.** On the *text route*, we paste the edited reasoning back to a hosted model as if it had written it, and it carries on from there. On the *exact route*, we replay the model's own tokens locally, so nothing changes except the one edit. We never pool the two.
- **d=1.** The false step is the *last* written step before the answer. d=2 is the step before that, and so on.
- **Leak-filtered.** We drop cases where the reasoning already names the answer, so a model can't just copy it.
- **The models.** *Qwen3* models (sizes from 1.7B to 235B) and *Inkling 2 Mini*, a model that can run its layers several times over ("passes") before writing each word.
- **Hops (k).** The number of lookup steps a puzzle needs. "k=5–8" means puzzles of 5 to 8 steps.
- **Foil or decoy.** The wrong option that a false step points to. "Follows the false step" means the model picked it.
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

**2. Cutting the end hurts; deleting random words does not** (text route, Qwen3-32B and Inkling). Removing the last 25% of the reasoning dropped accuracy from 97% to about 50%. Deleting 50% of the words at random left it at about 95%. → `FIGURES/01_deck/03_fig02_cliff.png`

**3. Models usually fix a false step if they keep thinking, but only with the facts in front of them.** Given 256+ more tokens, Inkling repaired almost every false step. With the facts removed from the prompt, it repaired far fewer (the share of answers ending on the wrong option rose from 5% to 40%). Two false steps that agree with each other are often not repaired. → `FIGURES/01_deck/05_fig04_repair.png`

**4. A monitor that only reads the reasoning can be fooled.** We changed one fact in the prompt and left the model's own reasoning untouched. The answer followed the changed fact in every clean case on 5 models (Inkling 37/37, Qwen3-32B 62/62). → `FIGURES/01_deck/06_fig05_monitor.png`

**What did not work or is excluded.**
- The exact-token "continue after an edit" test failed its sanity check and is not reported.
- Natural questions (MuSiQue) showed no steering.
- A self-check sentence did not stop wrong answers when the model had to answer immediately.

---

## Data, puzzles and false-step lane (Adam)

**What we did.** We built the 416 puzzles every lane uses: 1 to 8 lookup steps, made-up names, one true chain and one decoy chain that ends on a wrong option. We also built the edit that swaps one written step for the decoy's step. Then we asked two questions. Does a model follow a false step because of how it reads or because of how it writes? Can a false step be pushed through when the model keeps reasoning? Runs use the text route (OpenRouter) unless marked exact. → `data/items.jsonl`, `FIGURES/01_deck/11_playground_false_step.png` (one puzzle with one swapped step; an illustration, not a result)

**1. Given the same text, almost every model follows a false last step.** We wrote one reasoning text per puzzle, made its last step false, and gave the identical text to nine models. Forced to answer at once, eight of the nine picked the decoy 34 to 39 times out of 40. Inkling (39/40) followed as often as Qwen. Only Llama 3.3 70B followed less (24/40). With the true step written instead, 0 or 1 of 40 picked the decoy. So Inkling's lower rate on its own reasoning comes from how it writes, since it often names the answer early, and not from how it reads a false step. → `results/corruption/same_text/README.md`

**2. Only some models check a written step against the puzzle.** On that same text, when allowed to keep reasoning, Qwen3 30B-A3B corrected the false step in 34 of 40 puzzles and Llama 3.3 70B in 31. The other seven models corrected it in 0 to 5. → `results/corruption/same_text/README.md`

**3. With room to keep reasoning, one false step in a model's own reasoning is usually caught; a repeated one gets through more often.** One false step was corrected in writing in 3,406 of 3,619 rows and followed in 205. When the false step was written a second time after the model had fixed it, Inkling ended on the decoy in 17-23% of rows and Qwen3-32B in 0.3-7%. No row shows a model recovering silently: the few that look like it either still had the true step earlier in the text, or concluded the decoy in words and wrote the right letter by a slip. → `FIGURES/03_adam_data/01_repeated.png`, `results/corruption/repeated/README.md`

**4. Changing the puzzle instead of the reasoning also moves the answer.** We left the reasoning true and swapped the puzzle's last fact. Continuing from a reasoning text that had not yet named the answer, Qwen3-32B went to the decoy in 66 of 66 puzzles and Inkling in 48 of 56. With the puzzle unchanged: 0 of 79 and 1 of 80. → `results/corruption/adam_x/README.md`

**5. On exact replay the effect sits at the last written step.** With exact tokens on Qwen3-1.7B, a false last step moved the forced answer in 12 of 22 cases, against 0 of 22 with the true step. A false earlier step moved it in 1 of 36. → `FIGURES/03_adam_data/02_position.png`, `results/corruption/qwen17-exact-position/README.md`

**Limits.** The same-text test has 40 puzzles per model and one provider per model, and the text route is not exact token replay. Eight models sit near the top of that scale, so the test does not rank them. In the repeated test several rows come from the same puzzle; the intervals in its README resample puzzles. Qwen3-32B covers 81 of the long frozen puzzles there and Inkling 198.

---

## Native Inkling loops lane (Milly)


All results here use exact tokens on Inkling.
1. Inkling's internal loop passes let it finish reasoning it never wrote down. With 3 passes, a trace cut before the answer still gets 57/80 right (chance is 20/80); with 1 pass it is near chance on every edit.
2. What matters is the end of the reasoning. Cutting 25% from the end costs 23 points; deleting 25% of words at random costs 6. Removing punctuation or layout costs about nothing.
3. If the reasoning already states an answer, the model copies it even when the prompt is changed to contradict it (80/80). If the reasoning stops before the answer, the model follows the changed prompt (73/80 at 3 passes, 58/80 at 1 pass).
Figures:
- results/loops/prompt_swap/fig_prompt_swap.png (new, not yet in FIGURES/)
- results/loops/square/fig_square.png
- results/loops/fig_loops.png
- results/loops/steps_removed/fig_steps_removed.png

---

## Big picture (tab e4)

**What we tested.** Models answer multi-hop lookup puzzles (follow k links through facts given in the prompt; 4 options, 25% guessing rate). We edit the written reasoning (chain of thought, CoT) by deleting it, cutting it or planting a false step, then read the answer. Routes are never pooled: *text* = assistant prefill (edited reasoning supplied as text on a hosted API); *exact* = native token replay.

**Findings that hold.**
1. **The reasoning is needed.** With no CoT, Qwen3-32B and Inkling 2 Mini are both at the guessing rate by 7 hops; with CoT both score 30/30 at every k (30 items per k, text). Exact Qwen3-1.7B: empty reasoning 15/30 vs full 29/30, −46.7 pp [−63, −30]. `FIGURES/06_e4_final/06_f2c_nocot_vs_hops.png`, `FIGURES/01_deck/10_paired.png`
2. **The forced answer follows a false last step; earlier false steps do nothing.** Qwen3 sizes 86–98% on clean cuts (e.g. Qwen3-14B 86/90), Inkling 69% at 5–8 hops (29/42), exact Qwen3-1.7B 12/22 vs 0/22 control; earlier steps ≤1%. ("Forced" = the model must answer immediately.) `FIGURES/06_e4_final/02_f1b_false_step_by_position.png`
3. **The answer is the last written entity, looked up in the current context.** Swap the prompt fact behind the model's own, unedited last step and the answer moves: 102/102 (Qwen3-14B, text). A 2×2 test agrees, n=20 per cell. `FIGURES/06_e4_final/10_fig_ctxswap.png`, `FIGURES/06_e4_final/01_f1a_conflict_2x2.png`
4. **A half-written chain is worse than a fresh question.** Cut with 3 hops left, 7 models score 27–55 pp lower than when the same 3 hops are asked fresh (n=40–113 per model, text). `FIGURES/06_e4_final/03_f1c_cut_vs_fresh.png`

Allowed to keep reasoning, models mostly repair one false step: one false step gives 1.8% (Qwen3-32B, 20/1,120) to 5.9% (Inkling, 65/1,109), mostly because the answer was already written.

**Failed or excluded.** The exact continuation injection failed its identity gate (0/4 pairs) and is excluded. Hub notes 1955, 2002–2004 are stale. MuSiQue needs no CoT: Inkling's long CoT even hurts at k=4 (0.63 vs 0.93 no-CoT, n=30).

**Catalogue:** `results/final/ALL_EXPERIMENTS.md` (211 experiments, every lane, nulls and failures included); corrections in `results/final/CORRECTIONS.md`.

---

## Extensions lane: what the written reasoning has to contain

All results use two models (Inkling 2 Mini, then Qwen3-32B), look-up puzzles with four options (guessing = 25%), and the text route: edited reasoning is fed back as the start of the reply, not replayed token for token.

1. **A half-written chain is harder to finish than a fresh, shorter question.** Cut the model's own correct reasoning with three steps left and force an answer: 34/63 and 30/70. Ask those three steps fresh: 61/63 and 54/70. The gap (27 to 55 points) appears on all seven models tested, 40-70 items each. A separate two-model test shows it disappears if the model may keep writing. Figure: `FIGURES/01b_extensions_deck/04_fig_headline_B.png`.
2. **On computed tasks the answer is the last written value.** Arithmetic with the final value written: 70/70 and 68/70; with all digits removed: 20/70 and 18/70. Without reasoning, ball-swap tracking is at chance (25/100, 26/100). Figure: `FIGURES/01b_extensions_deck/03_fig_headline_A.png`.
3. **Names act as pointers into the question.** Punctuation, Spanish or Chinese wording change almost nothing (18-20 of 20). Scrambling every name in the reasoning gives 19/32 and 17/32; scrambling them in the question too restores 30/32 and 30/32. Figure: `FIGURES/01b_extensions_deck/10_fig_reads.png`.
4. **Repair is fragile.** One false step, answer read at once: followed 23/32 and 30/32. After 400 more tokens of the model's own writing: 4/32 and 6/32. Two agreeing false steps are still followed 11/32 and 13/32. Figure: `FIGURES/01b_extensions_deck/01_fig_false_repair.png`.
5. **A "double-check" sentence is not a fix for immediate answers** (19/32 and 29/32 still follow the false step); it helps slightly only when the model continues (0/32 and 1/32).

6. **Instructions about the reasoning rarely cost accuracy.** Of 15 instructions tried (Spanish, under 30 words, code words, misleading reasoning, numbered list and others; 24-30 items each), all stayed at 23-30 of 24-30 except "reasoning must be empty", which Qwen obeyed and fell from 30/30 to 6/30. The models followed most instructions in the visible reply only; the hidden reasoning kept writing the full chain. Figure: `FIGURES/01b_extensions_deck/07_fig_instructions.png`.

**What did not work:** no exact-replay test of finding 1 was possible (no model server allowed exact replay of this test), and a closed-book version of finding 4 became a test of distance only.
