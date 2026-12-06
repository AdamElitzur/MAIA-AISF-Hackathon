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
