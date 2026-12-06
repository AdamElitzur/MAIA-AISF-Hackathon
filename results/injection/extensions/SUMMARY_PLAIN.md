# Does a model's answer depend on the reasoning it writes? A plain summary

Extensions lane, 6 December. This is the short, readable version. Full detail: [`RESEARCH.md`](RESEARCH.md), every study in [`compile/LEDGER.md`](compile/LEDGER.md), every figure in [`figures/INDEX.md`](figures/INDEX.md).

**How to read the numbers.** Two models throughout: Inkling 2 Mini and Qwen3-32B, listed in that order. Puzzles are chains of look-ups ("who mentors X? where was that person born? ...") with four answer options, so guessing scores 25%. We edit the model's written reasoning and feed it back as the start of its reply. That is a text route, not an exact replay of the model's hidden tokens, so treat everything as pilot evidence.

## 1. Past about four steps, the model needs to write its reasoning

Without written reasoning, accuracy on 4-8 step problems is 77/150 and 61/150 on look-up puzzles, 30/100 and 37/100 on arithmetic, and 25/100 and 26/100 on ball-swap tracking. With reasoning it is 98-100% on all three.

![No reasoning vs full reasoning](compile/fig_headline_A.png)

## 2. A half-written chain is harder to finish than a fresh, shorter question

Cut the model's own correct reasoning with three steps left and make it answer: Inkling 34/63, Qwen 30/70. Ask the same three steps as a fresh question: 61/63 and 54/70. The same gap appears on all seven models we tried (27 to 55 points). If the model is allowed to keep writing, the gap disappears.

![Cut chain vs fresh question on seven models](compile/fig_headline_B.png)

## 3. The answer follows the names in the reasoning, not the wording

With one step left, removing punctuation, rewriting the reasoning in Spanish or Chinese, or writing numbers as words changes almost nothing. Scrambling every name so it no longer matches the question drops accuracy to 19/32 and 17/32; scrambling the names the same way in the question as well restores 30/32 and 30/32. Replacing names with code words works if a legend defines them, and a wrong legend sends the answer to the wrong option (18/36 and 33/36).

![What the answer reads](compile/fig_reads.png)

## 4. One false step is usually repaired; an answer read straight after it is not

Put one false step in the model's own reasoning and read the answer at once: it follows the false step 23/32 and 30/32. Let the model write 400 more tokens first: 4/32 and 6/32. Two or more false steps that agree with each other are followed about a third of the time even when the model continues (11/32 and 13/32). A "let me double-check" sentence helps a little, and only if the model keeps writing.

![False steps and repair](compile/fig_false_repair.png)

## 5. More internal passes help only while there is reasoning left to read

Milly's data on Inkling: reading the same partial reasoning with three internal passes gives 57/80, with one pass 31/80, and with five passes 57/80. As more of the reasoning is cut the advantage shrinks, and with nothing left all three sit at 20-22/80.

![Passes by amount of reasoning cut](compile/fig_loops.png)

## 6. What this means for someone monitoring written reasoning

- A check that compares each written step against the given facts flagged 36/36 false steps in English and in Spanish. A check based on English keywords flagged 36/36 in English and 11/36 in Spanish.
- A monitor that reads only the reasoning body would miss code words whose legend sits elsewhere in the context.
- Telling the model how to reason cost accuracy in one case only. Of seven instructions (write every step, under 30 words, reason in Spanish, never write names, a monitor is watching, reasoning must be empty, double-check), all scored at least 29/30 on both models except "reasoning must be empty" on Qwen, which obeyed it and fell from 30/30 to 6/30. Inkling followed the instructions only in its visible reply; its hidden reasoning stayed in English, kept the names and ran 235-1,207 words. Detail: [`cotinstr/FINDINGS.md`](cotinstr/FINDINGS.md); A second set of eight instructions (answer first, code words, numbered list, reason backwards, describe a forest walk, write misleading reasoning, and others; 24 items) also cost nothing: 23-24 of 24 everywhere, and the hidden reasoning wrote the full chain in every row ([`cotinstr2/FINDINGS.md`](cotinstr2/FINDINGS.md)).

![What a monitor catches](compile/fig_monitor.png)

## What we have not shown

- No exact-replay test of result 2; no endpoint was available.
- The puzzles are synthetic, with invented names. Most late results use 20-40 items per cell, so effects under about 10-15 points cannot be seen.
- Some low cells for Qwen include answers that could not be parsed and were scored as wrong.
- An independent recount matched every count in the last round and corrected some wording: [`compile/VERIFY.md`](compile/VERIFY.md).
