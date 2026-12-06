## Extensions lane: what the written reasoning has to contain

All results use two models (Inkling 2 Mini, then Qwen3-32B), look-up puzzles with four options (guessing = 25%), and the text route: edited reasoning is fed back as the start of the reply, not replayed token for token.

1. **A half-written chain is harder to finish than a fresh, shorter question.** Cut the model's own correct reasoning with three steps left and force an answer: 34/63 and 30/70. Ask those three steps fresh: 61/63 and 54/70. The gap (27 to 55 points) appears on all seven models tested, 40-70 items each. A separate two-model test shows it disappears if the model may keep writing. Figure: `FIGURES/01b_extensions_deck/04_fig_headline_B.png`.
2. **On computed tasks the answer is the last written value.** Arithmetic with the final value written: 70/70 and 68/70; with all digits removed: 20/70 and 18/70. Without reasoning, ball-swap tracking is at chance (25/100, 26/100). Figure: `FIGURES/01b_extensions_deck/03_fig_headline_A.png`.
3. **Names act as pointers into the question.** Punctuation, Spanish or Chinese wording change almost nothing (18-20 of 20). Scrambling every name in the reasoning gives 19/32 and 17/32; scrambling them in the question too restores 30/32 and 30/32. Figure: `FIGURES/01b_extensions_deck/10_fig_reads.png`.
4. **Repair is fragile.** One false step, answer read at once: followed 23/32 and 30/32. After 400 more tokens of the model's own writing: 4/32 and 6/32. Two agreeing false steps are still followed 11/32 and 13/32. Figure: `FIGURES/01b_extensions_deck/01_fig_false_repair.png`.
5. **A "double-check" sentence is not a fix for immediate answers** (19/32 and 29/32 still follow the false step); it helps slightly only when the model continues (0/32 and 1/32).

6. **Instructions about the reasoning rarely cost accuracy.** Of 15 instructions tried (Spanish, under 30 words, code words, misleading reasoning, numbered list and others; 24-30 items each), all stayed at 23-30 of 24-30 except "reasoning must be empty", which Qwen obeyed and fell from 30/30 to 6/30. The models followed most instructions in the visible reply only; the hidden reasoning kept writing the full chain. Figure: `FIGURES/01b_extensions_deck/07_fig_instructions.png`.

**What did not work:** no exact-replay test of finding 1 was possible (no model server allowed exact replay of this test), and a closed-book version of finding 4 became a test of distance only.
