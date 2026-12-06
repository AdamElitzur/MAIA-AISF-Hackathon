# Limits, judges' questions, and what comes next

Terms used here. **Chain of thought (CoT)**: the step-by-step reasoning a model writes before its answer. **Lookup puzzle**: a synthetic task where the prompt lists invented facts ("Mira's mentor is Tobin") and the question needs k chained lookups (k "hops"). There are four answer options, so chance is 25%. **Text prefill route**: we edit the reasoning and place it at the start of the model's visible reply through OpenRouter, with hidden reasoning switched off. **Exact route**: we edit token IDs inside the model's own thinking block and replay them (Qwen3-1.7B on Modal, Alan; Inkling loops on B200, Milly). **Forced answer**: we stop the reasoning and ask for the letter at once. **Continue**: the model keeps writing before it answers. Unless marked, numbers are text prefill route, temperature 0, Inkling 2 Mini and Qwen3-32B.

## 1. Limits, ranked by how much each could change the story

**1. Text prefill route vs. edits inside hidden reasoning.** *Threat:* a model may treat edited text in its visible reply as a draft answer, not as its own thinking. *Against it:* where both routes exist they agree in direction (routes/). Empty reasoning hurts on the exact route: Qwen3-1.7B 15/30 vs 29/30 with full reasoning, −46.7 pts [−63.3, −30.0] (Alan, Arjun). A false last step steers a forced answer: exact 12/22 (55% [35,73]) vs 0/22 unedited. Earlier false steps do not: exact 1/36; text below 1%. *Open:* cutting the chain short, the cut-vs-fresh gap, correction during continuation and the monitor have no exact-route check. The exact continuation pilot failed its identity gate. Sizes cannot be compared because no model was run on both routes.

**2. Synthetic lookups vs. natural tasks.** *Threat:* the effects may only exist in puzzles with invented names. *Against it:* computed tasks show the same pattern, with a lower threshold. Arithmetic without reasoning is 30/100 and 37/100 at 4-8 steps, vs 139/139 and 140/140 with it. Ball-swap state tracking is 25/100 and 26/100 vs 98/100 and 100/100. *Open:* natural sets do not test the claim. MuSiQue is at ceiling without reasoning (88/90 Inkling, 90/90 Qwen). Closed-book TwoHopFact gains only about 15-22 points from reasoning (natural/).

**3. Selection: correct traces and clean cuts only.** *Threat:* we cut only traces that were correct and wrote the chain step by step. *Against it:* the contrasts are paired within items. *Open:* Inkling's surviving items are harder. Without reasoning they score 21/63, vs 13/17 for dropped items (redteam/). Claims describe "a truncated step-by-step trace", not every trace.

**4. Forced answer vs. continued reasoning.** *Threat:* the forced readout is an unnatural input. *Against it:* a fresh question with the same readout scores 104/105, so the readout is not the cause. *Open:* the two regimes give different stories. When forced, the last written step decides. When continuing, Inkling is steered by a single false step in 65/1,109 rows (5.9%) and Qwen in 15/888 (stats/).

**5. Constructed vs. model-written traces.** *Threat:* our reduction sentence is ours, not the model's. *Against it:* reanchor/ deleted the model's own bookkeeping sentences. Inkling moved −1.5 [−10, +8] and Qwen +15 [+4, +25] (3 hops left). *Open:* the re-anchoring explanation describes what is sufficient, not what models naturally write. The coherent false chains are also our edits, not model errors.

**6. Model coverage.** The forced last-step effect varies by model. It is 82% for Qwen3-32B (286/350), 25% for Inkling (84/331), and 63-98% for Phi-4, GLM and Llama (Adam, more_models). Cut-vs-fresh now holds in six models: Qwen3-32B, 14B and 3.5-9B; Llama-3.3-70B, +28 [+15, +42]; Phi-4, +55 [+38, +72]; GLM-4.5-Air, +38 [+22, +55] (visible/, otherfam/). gpt-oss-20b could not be tested because its reasoning cannot be switched off.

**7. Single seed.** Temperature 0.7 with three seeds reproduces cut-vs-fresh. Inkling: +35 [+24, +48], 32 items. Qwen: +32 [+18, +47]. Greedy decoding had given +41 and +34 on the same items (temp/).

**8. Item clustering and post-hoc arms.** Some cell intervals count repeated rows from the same item, so they are too narrow (see the intervals question in section 2). The reduction-sentence and arithmetic zero-steps-left arms were added after the fact. The reduction effect holds in 3 of 4 models (Qwen3.5-9B: +3 [−8, +15]).

**9. Stale numbers, now corrected.** An early figure said "~98% of false steps corrected". That ran on a partial snapshot. Current rows: Inkling repairs explicitly in 81.2% [78.8, 83.4] of rows, repairs silently in 12.9% and follows the false step in 5.9% (n = 1,109; relabel/). Most corrections at k ≤ 5 are of edits that land after the model has already written the answer once: 4/570 followed. Edits that land in the first derivation are followed 60/262 (22.9% [18.2, 28.4]; k7/). Scoring itself checks out. A hand-read of 96 raw rows found 0 parsing or labelling errors (upper bound 3.8%). An automated re-score of 13,433 rows found 0 mismatches (handcheck/).

## 2. Judges' questions

**Isn't this just prefill?** Partly, and we say so. The direction is confirmed inside hidden thinking on the exact route: a false last step steers 12/22, vs 0/22 unedited and 1/36 for earlier steps (Qwen3-1.7B). Truncation and cut-vs-fresh are text-route only.

**Why care about lookup puzzles?** They let us count hops and plant a known error. Arithmetic and state tracking replicate the threshold: 25-37/100 without reasoning vs 98-100% with it. On natural multi-hop sets the models do not need reasoning at all, so those sets cannot test reliance.

**Your model repairs errors, so isn't the reasoning unimportant?** No. A repair re-reads the fact from the prompt, and that needs the facts to be visible. With facts hidden, a false last step and no edit both sit near chance: 15-22% vs 13-21% (tab e4). Swap the context fact and the answer flips while every written step stays true: 102/102 (Qwen3-14B). Repair is also weaker than it first looked: Inkling follows 22.9% of edits placed in its first derivation.

**Does the monitor only work because you planted the errors?** Largely, yes. The prompt fact-check catches 323/323 Inkling and 41/41 Qwen steered answers. But a steered continuation restates the false link last, so this is close to true by construction (redteam/). On self-consistent false chains, recall drops to 17/21 and 27/36. Just before a forced answer, every monitor is at chance. On arithmetic, a recompute monitor misses every wrong answer whose written reasoning is correct: Inkling 0/33, Qwen 1/73 (compmonitor/). No monitor has been tested on natural errors.

**What about models that reason in hidden passes?** Inkling can loop its layers. Read with 3 passes, the same pre-answer text gives 57/80 correct vs 31/80 at 1 pass (exact Inkling; chance is 20/80 for this cohort; Milly). Extra passes finish hops that were never written. The full square of 1, 3 and 5 passes was still running at writing time.

**Is the half-written chain result a prompt-format artifact?** The evidence says no. The fresh question with the same CoT prompt and forced readout scores 104/105. The gap holds at temperature 0.7 and in six models across three families. Removing prefixes that already name an option leaves it unchanged or wider (tab e4 leak check).

**Is the hop threshold a model constant?** No. k50, the hop count at which no-reasoning accuracy falls to half, is 5.40 [5.05, 5.75] (Inkling) and 4.35 [4.00, 4.85] (Qwen) on one item set. On fresh items it is 4.90 and 4.10 (distractors/). Call it "4-5 hops on this task family".

**Doesn't the answer depend only on the last step?** For Qwen's forced answers, mostly. For Inkling, earlier lookups also carry weight. Keeping only the last lookup costs −20 pts [−29, −11] (reanchor/). Random deletion of half the words is harmless (74/78, 74/79) because traces repeat entity names.

**Can a coherent lie survive?** Yes. Two consistent false steps steer 21/80 (Inkling) and 36/102 (Qwen3-32B), vs 0/80 and 6/103 for one step. In Qwen3.5-9B the rate is 156/224 (tab e4).

**Are your intervals too narrow, given the many rows per item?** Some cell intervals are. The paired claims were re-run with an item-clustered bootstrap, and 21 of 23 survive Holm correction. Keeping only one row per item changes nothing. For example, Inkling follows a re-imposed false step in 69/359 items (19.2%), and the pooled rate is 18.6% (stats/).

**Does correction during continued reasoning hold inside hidden thinking?** We do not know. The exact rerun with the fixed runner had not landed when this was written.

**Does any of this transfer to frontier models with hidden reasoning?** We do not know. gpt-oss-20b blocked our edits, and we tested no closed model.

## 3. Vision and next steps

1. **Exact-route cut-vs-fresh and continuation.** Qwen3-1.7B, 30 held-out items, identity gate first. Compare a cut with 3 hops left, the cut plus a reduction sentence, a fresh sub-question, and continuation after a false last step. If the cut ≈ fresh inside hidden thinking, the re-anchoring explanation is a prefill effect. Cost: one H100 slot, about one hour.
2. **Loop depth × truncation.** Exact Inkling at 1, 3 and 5 passes on the same chains cut with 0-3 hops left. If extra passes close the cut-vs-fresh gap, the written chain matters less as computation moves inward. Cost: 2-3 B200 hours.
3. **Natural errors.** Collect the model's own wrong intermediate steps on harder closed-book items. Then test whether the fact-check monitor's recall stays above 80% at a false-alarm rate below 10%. If it does not, the monitor result is an artifact of planted errors. Cost: about 2k API calls.
4. **Coherence dose.** Chain 1-4 consistent false steps and record how often the answer follows the false chain and how often the monitor catches it (chaindose/ has a partial pilot). A steep dose curve with falling recall would make coherent deception the main risk. Cost: about 1k calls.
5. **Hidden-thinking frontier model.** Run cut-vs-fresh through a provider that allows editing the reasoning channel. A null result would limit everything here to open models. Cost: about 500 calls, if access exists.

**What it means.** The written chain is not decoration. Past about four lookup hops, or one or two computed steps, the answer needs it, and a forced answer reads its last step. That makes the end of the chain the place to monitor. It is also a place a coherent false chain can exploit: two consistent false steps already steer a quarter to a third of answers. Three findings limit how far supervisors can rely on written reasoning. Short computations never need to appear in text. A true-looking chain can sit on a tampered context. Inkling, given more internal passes, finishes hops it never wrote. As more computation moves inside the model, the visible chain will carry less of the work. Supervision should then check the chain against the context, not just read it. It should also test, model by model, how many hops are done silently before trusting what is written.

*Credits: Alan (exact Qwen replay), Arjun (ablation), Adam (puzzles, playground, repeated corruption, more models), Milly (Inkling loops), tab A (headline figures), tab e4 (model scale, leak check, context swap), extensions lane (the rest). Footnote: where ANSWERS.md and redteam/ or stats/ disagree, the later redteam/ and stats/ numbers are used.*
