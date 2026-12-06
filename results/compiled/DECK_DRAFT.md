# Deck draft: "Models read the last thing they wrote"

Draft for the Lead, about 21:40 UTC (4:40 p.m. EST). The Lead owns the deck and decides on slide 4b. Sources: `writeup/PRESENTATION_CHECKPOINT.md` (Lead's five-slide spine), `results/NARRATIVE.md` v4, `results/injection/writeup/REPORT.md`, `summary.md` and `results/final/FINAL_RESULTS.md` (corrections table). No new numbers: every number below is copied from those files.

**Rules applied on every slide**
- Every number carries its route. *Text* = OpenRouter assistant prefill (`or_text_prefill`), an approximation. *Exact* = native token replay (Qwen3-1.7B on Modal; Inkling varloop on B200). Routes and cohorts are never pooled.
- Context swap is worded as "the model's own, unedited reasoning". Do not claim the written steps are all true.
- Arithmetic is not a null result: the last written value is copied. MuSiQue showed no steering. The exact continuation injection failed its identity gate and is excluded.
- Qwen3-30B-A3B context-swap tallies are on the Lead's audit hold. Use the Qwen3-14B panel.

**Speaking-time budget (main slides, 6:00 total)**

| Slide | With 4b | Without 4b |
|---|---|---|
| 1 Setup | 0:45 | 0:50 |
| 2 Method | 0:45 | 0:55 |
| 3 Exact Qwen ablation | 1:00 | 1:15 |
| 4 Native Inkling square | 1:05 | 1:20 |
| 4b False last step (proposed) | 1:00 | — |
| 5 Monitoring | 1:00 | 1:15 |
| Close: vision / next steps | 0:25 | 0:25 |
| **Total** | **6:00** | **6:00** |

Speaker notes are 40–60 words each, about 20–25 seconds. The bullets fill the rest of each slot.

---

## Slide 1: Setup

**Title:** Puzzles with known answers let us score every reasoning edit

- Fictional facts sit in the prompt; answers need k hops
- Each puzzle has one gold path and one plausible decoy
- Frozen benchmark: 416 items, k=1–8; core cohort 80 held-out, k=5–8

**Figure:** `results/corruption/playground/playground_false_step.png`. Crop it to the puzzle, or redraw the facts as a path through named nodes. This is one live run, shown only as an illustration.

**Speaker notes (55 words):** Each puzzle is a chain of made-up facts, for example "A's mentor is B, B lives in C". All facts are in the prompt, so we test whether the model uses its written steps rather than memory. We know the correct path and a decoy path. That tells us which answer each edit should produce.

**Likely judge question:** Why synthetic puzzles instead of real questions?
**Answer:** We need a known path and a decoy to score an edit exactly; on natural MuSiQue questions false steps did not steer the answer, which we report as a scope limit.

---

## Slide 2: Method

**Title:** We hold the question fixed and edit only the reasoning

- Edits: random deletion, ending cut, empty trace, one false step
- Forced one-letter answer; Inkling reader runs 1, 3 or 5 passes
- Text route = OpenRouter prefill; exact = token replay; never pooled

**Figure:** the method schematic from `writeup/method_figure.py`. No PNG is committed, so render it first. Show intact, scattered gaps and a removed ending, and label the reader's loop count on the Inkling lane.

**Speaker notes (57 words):** We take reasoning a model wrote, change it, then make the model pick an answer immediately. Exact runs replay token IDs inside the thinking block. Text runs paste the edited reasoning as the start of a hosted model's reply. That route is an approximation, so we report it separately. For Inkling we also vary its internal passes.

**Likely judge question:** Is pasting edited text the same as the model's own reasoning?
**Answer:** No, it is an approximation, so every number is labelled by route, and the main ablation and false-step results each have an exact-replay check.

---

## Slide 3: Removing the whole trace costs 14 of 30 answers

**Title:** Removing the whole trace costs 14 of 30 correct answers

- Exact Qwen3-1.7B, n=30, hops 1–5: full 29/30, empty 15/30
- Exact: 30% random deletion or 30% placeholders also 29/30
- Exact: empty minus full −46.7 pp (95% CI −63.3 to −30.0)

**Figure:** `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` (exists). Keep n=30, hops 1–5 and the −46.7 pp interval visible. The interval is an item bootstrap.

**Speaker notes (55 words):** This is exact token replay on Qwen3-1.7B with 30 held-out puzzles. Deleting 30% of the trace, or replacing it with placeholders, changes no answer. Deleting all of it costs 14 answers. One caveat: these full traces may already state the answer, so a partial deletion can leave it readable. Later slides cut before the answer.

**Likely judge question:** Why does deleting 30% of the trace change nothing?
**Answer:** The full trace may still state the answer after deletion, which is why the later experiments cut the trace before its first answer claim.

---

## Slide 4: Native Inkling square

**Title:** Where the edit lands and how much the reader computes both matter

- Exact Inkling, n=80, no removal: 3 passes 57/80, 1 pass 31/80
- Exact, 3 passes, 25% removed: random words 52/80, ending 38/80
- Exact, paired: passes +32.5 pp [21.3, 43.8]; position +17.5 pp [6.3, 28.8]

**Figure:** `writeup/fig_inkling_checkpoint.png` (exists; vector `writeup/fig_inkling_checkpoint.pdf`; rebuild with `python writeup/plot_inkling_checkpoint.py`). Alternate: `results/compiled/figs/fig03_loops.png`, generated by the compile agents. It exists now; check that it shows the native square and not the hosted interim figure. Run `square-20261206-154621`, 4,800/4,800 rows.

**Speaker notes (60 words):** We use the same 80 Inkling traces at hops 5 to 8, replayed natively and cut before the answer. With three passes, its post-training setting, Inkling answers 57 correctly. With one pass it answers 31. Removing a random quarter of the words costs five answers. Removing the last quarter costs nineteen. One and five passes are outside its training setting.

**Likely judge question:** Do loop passes explain why Inkling differs from Qwen?
**Answer:** No: the two models differ in many ways, and our pass evidence is within Inkling only, with 1 and 5 passes outside its post-training setting.

---

## Slide 4b (proposed, Lead decides): A false last step steers the answer

**Title:** A false last written step steers the answer; earlier steps do not

- Text, own reasoning, leak-clean k=5–8: Qwen 92–100% (n=32–62), Inkling 29/42
- Text, identical text (n=40 each): 8 of 9 readers follow 85–98%
- Earlier step: text ≤1% (n=266–276); exact Qwen3-1.7B 1/36

**Figure:** `results/injection/deck/fig_false_last_step.png` (exists). Alternate or second panel: `results/compiled/figs/fig07_writer_reader.png`, generated by the compile agents. It exists now; check it before use.

**Speaker notes (59 words):** We replace the model's last written step with a wrong entity and force an answer. On the text route, Qwen models nearly always follow it. Inkling follows less on its own traces, yet follows 39 of 40 on identical text. Exact replay agrees: 12 of 22, against 0 of 22 for a true step. Earlier edits do almost nothing.

**Likely judge question:** Is Inkling more robust to false steps?
**Answer:** Not as a reader. On identical text it follows 39/40 (text route), so its lower rate on its own traces comes from the text it writes.

*Lead notes:* the clean Inkling rate is 29/42 (69%) on the 80-item k=5–8 cohort. The pooled k=1–8 rate is 25–28%, a different cohort. Do not mix the two. Llama-3.3-70B is the exception at 24/40. A full-size text replication on 200 items gives Qwen3-32B 85.3% at d=1 against 1.0% at d=2, and Inkling 41.9% against 0.0% (unfiltered).

---

## Slide 5: What a monitor should check

**Title:** Monitors should check the final written step and its source fact

- Text: a fact check catches single errors 323/323 (Inkling), 41/41 (Qwen)
- Text: two agreeing false steps: only 17/21 and 27/36 caught
- Limits: synthetic chains, mostly text route; MuSiQue showed no steering

**Figure:** per the Lead, repeat the puzzle's final edge (crop from `playground_false_step.png`) next to a short limitations box. Optional: panel B of `results/compiled/figs/fig05_monitor.png`.

**Speaker notes (55 words):** For monitoring, the lesson is where to look. On these lookup tasks the answer depends most on the last written step and the prompt fact it points to. A simple fact check catches single planted errors but misses some when two false steps agree. The tasks are synthetic, and natural MuSiQue questions showed no steering.

**Likely judge question:** Would a monitor that reads only the reasoning catch this?
**Answer:** Not context tampering: swapping a prompt fact moved Qwen3-14B's continued answer 102/102 while its own reasoning was unedited (text route), so a monitor must also check the facts the step cites.

---

## Closing slide: Vision and next steps

**Title:** Next: monitor the final step, stress-test silent computation, widen tasks

- Weight the last written step and the prompt fact it cites
- Add a loop-count stress test to CoT monitoring evaluations
- Next tasks: computed chains and natural questions that need derivation

**Figure:** `results/compiled/figs/fig01_hero.png`, generated by the compile agents. It exists now; check that it is labelled by route before use.

**Speaker notes (56 words):** Three takeaways. Written reasoning matters for these answers, mostly at its end. A reader with more internal computation gets more from the same partial text. Context tampering can move an answer behind reasoning that looks clean. Next we would test computed chains and natural tasks, and build monitors that check the final step against its facts.

**Likely judge question:** What result would change your conclusion?
**Answer:** False last steps failing to steer answers on natural tasks whose answer is derived in the text, or exact replay disagreeing with the text route at larger n.

---

# Backup slides

## Backup 1: Truncation cliff

**Title:** Cutting the ending hurts far more than random word deletion

- Text, cut last 25%: Qwen3-32B 97%→48% (n=79), Inkling 97%→55% (n=74)
- Text, delete 50% of words at random: 94% (n=79), 95% (n=78)
- Text: 25% cut stays above no-CoT floor, 32% and 44% (n=80)

**Figure:** `results/compiled/figs/fig02_cliff.png`, generated by the compile agents (exists now; check it). Fallback: `results/injection/cliff/fig_cliff.png`.

**Speaker notes (59 words):** Every arm cuts the trace before its first answer claim, so the model cannot copy a written conclusion. On the text route, removing only the last 2%, about four words, costs Qwen3-32B 12 points. Position matters: the same 25% block removed from the start or middle leaves accuracy at the clean level. Removing it from the end does not.

**Likely judge question:** Is this just an effect of shorter text?
**Answer:** No: on the same items, deleting 50% of words at random costs 2–4 points, while cutting the last 25% costs 42–49 points (text route).

---

## Backup 2: Repair dynamics

**Title:** Models that keep reasoning usually repair a single false step

- Text, continued: ends false Qwen3-32B 20/1,120, Inkling 65/1,109
- Text, Inkling: edit before answer written followed 60/262; after 1/247
- Text (n=40): Inkling foil 6% by 256 tokens; Qwen3-32B 23% at 1,024

**Figure:** `results/compiled/figs/fig04_repair.png`, generated by the compile agents (exists now; check it). Fallback: `results/injection/surge/recovery_budget/recovery_budget.png`.

**Speaker notes (54 words):** When the model keeps reasoning after our edit, it usually notices the conflict with the prompt facts and corrects the step in writing. Repair has limits. It mostly happens when the true value is already on the page. Qwen3-32B is slower to recover. Two consistent false steps are followed far more often than one.

**Likely judge question:** Do models fix false steps silently?
**Answer:** Under Adam's rule (correct answer, true intermediate never rewritten) we found 0 silent repairs in 2,868 text-route rows, but a rule that requires a retraction flags 6.7–22.1% of Inkling repairs, so the answer depends on the definition.

---

## Backup 3: Monitoring and context swap

**Title:** Tampering with one prompt fact moves answers behind unedited reasoning

- Text, Qwen3-14B: fact swapped 102/102 follow the swap; unchanged 0/102
- Text: Inkling 37/37 and Qwen3-32B 62/62 follow the swapped fact
- Text, gpt-4o-mini monitor with facts flags 126/150 and 127/150

**Figure:** `results/compiled/figs/fig05_monitor.png`, generated by the compile agents (exists). **Check before use:** panel A includes a Qwen3-30B-A3B 139/139 bar, and the Lead has those tallies on audit hold. Crop or grey that bar, or show the Qwen3-14B panel only.

**Speaker notes (56 words):** Here the model's own reasoning is unedited, and we swap the last-hop fact in the prompt. On prefixes that have not yet named the answer, the continued answer follows the swapped fact every time. Inkling resists false written steps on its own traces, but it follows tampered context too. A reasoning-only monitor would see nothing wrong.

**Likely judge question:** Why not show Qwen3-30B-A3B?
**Answer:** Its context-swap tallies are on the Lead's audit hold because the clean filter could not be independently reproduced, so we show the verified 14B result and the Inkling and Qwen3-32B replication.

---

## Backup 4: Scope beyond lookup

**Title:** A false last written value also steers arithmetic, but not MuSiQue

- Text, arithmetic: false final value copied 139/139 Inkling, 137/140 Qwen3-32B
- Text, arithmetic: mid-chain false value followed 0/32; 32/32 if recomputed downstream
- Text, MuSiQue (k=2–4): false steps did not steer answers

**Figure:** `results/compiled/figs/fig06_scope.png`, generated by the compile agents (exists now; check it).

**Speaker notes (56 words):** Arithmetic does not give a null result. When the final written value is wrong, both models copy it. A wrong value earlier in the chain matters only if later lines are recomputed from it. Closed-book, a false bridge still moves forced answers, more weakly (text route, n=37–47 per cell). On MuSiQue, false steps did not steer.

**Likely judge question:** Does this hold for natural questions?
**Answer:** Not yet shown: on MuSiQue, false steps did not steer, and its k=2–4 items barely need reasoning (no-CoT 88/90 and 90/90, text route).

---

## Open checks for the Lead
- Accept or decline 4b. If you decline it, move its exact 12/22 vs 0/22 result into the slide 3 or slide 5 notes as a judge answer.
- Render the method schematic to PNG; none is committed.
- Check `fig05_monitor.png` for the 30B bar before it is shown (see Backup 3).
- Check the compile-agent figures (`fig01`–`fig07` in `results/compiled/figs/`) against the route labels above before export.
