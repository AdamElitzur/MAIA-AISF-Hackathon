# Narrative v3: "Models read the last thing they wrote"

Status: **v3, 16:08 EST.** Merges the replies to v1 (Milly `205752`, Adam `205916`, tab e4 `210146`, extensions tab, UI-tab number check) and the Lead's 4:00 deck selection (`205751`, `writeup/PRESENTATION_CHECKPOINT.md`). Extensions are cited from `results/injection/extensions/<name>/FINDINGS.md`, now on main. Owner francesco-claude. Human entry point: `summary.md` (Lead). Artifact index: `results/SHARED_RESULTS.md` (tab e4). This page is the narrative and deck proposal only. The Lead owns the deck file. This page proposes the slide order and one added slide, and it lists the sources. Route and cohort are on every claim. Text route (`or_text_prefill`) and exact token replay are never pooled.

## One sentence (Milly's fix applied)
**On multi-step lookup, arithmetic and state-tracking chains, models take the answer from the end of their written reasoning. Swap the last written step for a wrong entity and 8 of 9 models answer with that entity (85-100%). Corrupt an earlier step and almost nothing changes (≤2%). Extra silent passes let Inkling finish missing final steps on the same partial text (39% at 1 pass, 71% at 3), but the written ending still matters.**

## Deck: Lead's 5 slides plus one proposed slide (4b)
| # | beat | claim (numbers) | figure | route, cohort | sign-off |
|---|---|---|---|---|---|
| 1 | **Setup** | Each puzzle has a known path through the prompt facts and a plausible decoy, so an edit to the reasoning can be scored exactly. | `results/corruption/playground/playground_false_step.png` (crop to the puzzle) | one live run, illustration only | Adam ✅ |
| 2 | **Method** | Hold the question fixed, edit the trace, read one of four answer labels. Inkling lane labelled with reader passes. | `writeup/method_figure.py` | n/a | Lead |
| 3 | **Removing the trace costs answers** | Exact Qwen3-1.7B: full trace or either 30% edit 29/30; empty trace 15/30; −46.7 pp [−63.3, −30.0]. Text route: without CoT, Qwen3-32B falls from 80% at k=4 to 33% at k=5, and Inkling reaches about 20% by k=8 (n=30/cell). With CoT, both are at 100% at every k. Cut the reasoning 3 hops short: letting the model continue scores 97%/100% (Inkling/Qwen3-32B), forced answering scores 58%/45%, and the gap holds on 7 models (`extensions/cutcontinue/`). | `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | exact, n=30, hops 1-5, item bootstrap | Lead headline; Arjun please confirm caption |
| 4 | **Where the edit lands, and how much the reader computes** | Native Inkling, same 3-pass traces: 3 passes 57/80 (71%) vs 1 pass 31/80 (39%), +32.5 pp [21.3, 43.8]; 5 passes 71%. At 3 passes, removing the last 25% scores 38/80 and removing a random 25% scores 52/80 (itself −6.25 pp [−11.25,−1.25] vs 57/80), a contrast of +17.5 pp [6.3, 28.8]. | `writeup/fig_inkling_checkpoint.png` (or Milly's `results/loops/square/fig_square.png`) | exact native varloop, B200, hops 5-8, n=80/cell, 4,800/4,800 rows | Milly ✅, Lead |
| **4b (proposed)** | **A false last step steers the answer** | Each model reading its OWN reasoning (leak-filtered): Qwen family 92-100%, Inkling 69% (k=5-8, leak-clean; pooled over k=2-8 Inkling is 25-34%), true-entity control 0-2%. Nine readers on IDENTICAL text: 8 of 9 at 85-98% (Inkling 39/40), Llama-3.3-70B 60%; in own-words wording Inkling 37/40, Qwen3-32B 34/40, Llama 15/40. The same edit one or more steps earlier (d≥2): ≤2%. **Beyond lookup:** a falsified final written value on arithmetic chains is copied 139/139 (Inkling) and 137/140 (Qwen3-32B). On state tracking, the forced answer reads the last written state 88-97% (Inkling) and 58-69% (Qwen). A false value mid-chain propagates only when the later lines are recomputed from it: 32/32, against 0/32 when they stay true (`extensions/nonlookup`, `statetrack`, `arithlocal`). Exact Qwen3-1.7B: 12/22 foil vs 0/22 true control. | **`results/injection/deck/fig_false_last_step.png`** (new) | text route, Adam held-out k=5-8; exact 22 items as backup | Adam ✅ same-text numbers; Lead to decide |
| 5 | **What a monitor should check** | (a) Check the final written inference against the facts. A fact check of written steps against the prompt catches 323/323 (Inkling) and 41/41 (Qwen) single planted errors, but only 17/21 and 27/36 when two false steps agree (`extensions/quotecheck`). (b) Continuing their OWN reasoning, models correct a false step visibly: 0 silent / 2,868 (Adam's classifier, 4 cohorts)¹. Handed a clean false chain, most models just follow it (7 of 9 stay on the decoy). Repair needs the true value already on the page: an edit placed before the true answer is written is followed 60/262, one placed after it 1/247 (`extensions/k7`). (c) Paraphrasing or translating the trace shows no observed loss, so the content carries the answer, not the exact wording. (d) Among parsed answers, punctuation and layout carry nothing (Inkling parse failures reach ~56% on punctuation arms). | Lead's limitations box. Optional backup: `results/injection/surge/recovery_budget/recovery_budget.png` | text route; Milly native perturbation 55-58/80 vs identity 57/80 | Adam ✅ wording |

### Slide 5 close and vision (one line each)
¹ Silent is defined two ways. Adam's rule is correct answer with the true intermediate never rewritten: 0 silent / 2,868. The extensions rule is correct answer with the false line never retracted: Inkling 6.7-22.1% of single false steps (hand-checked 59/60). Name the rule on the slide.

- Monitors should weight the final written steps and check the context as well as the chain. Tampering with a last-hop FACT in the prompt moves the answer while the model's own CoT is unedited: Qwen3-14B 102/102 on prefixes that have not yet written the answer (154/184 unfiltered). Inkling, which resists false written steps, follows tampered context too: 37/37 (Qwen3-32B 62/62; `surge/ctxswap_ink_qwen32/`). A recompute check on arithmetic misses wrong answers whose written text is all true: 0/33 and 1/73 (`extensions/compmonitor`).
- More silent computation (loops, latent reasoning) can finish steps the text never states, so a loop-count stress test belongs in CoT monitoring evaluations.
- Next: natural multi-hop QA. On MuSiQue, false steps never steered the answer (foil 0%), and Inkling's own CoT lowered accuracy at k=4 (0.63 vs 0.93 no-CoT, n=30). The effect needs a chain whose answer is derived in the text.

## Backup and judge questions (appendix)
- **Truncation cliff** (text route, n=80): Removing the last 25% drops Qwen3-32B 97→48% and Inkling 97→55%. Qwen3-30B-A3B drops 85→29%, with no-CoT at 19%. Random deletion of 50% of words keeps 93-96%. Source: `results/injection/cliff/`, `surge/cliff_qwen30b/`.
- **Block position:** only deleting the final block hurts. Source: `surge/block_position/`.
- **Temperature:** false-step following holds under sampling. Qwen3-32B is at 75% (T=0.7) and 71% (T=1.0). Inkling is at 46% and 45%, and the same items resist every time (pairwise agreement 0.84). Source: `surge/temperature/`.
- **Recovery budget:** continuing after a false step, Inkling escapes between 64 and 256 tokens (0.46→0.06 foil). Qwen is still at 0.23 after 1,024 tokens. Source: `surge/recovery_budget/`.
- **Closed-book (no facts in prompt):** a false written bridge still moves the answer. Forced: Qwen3-32B 2→30%, Inkling 5→22%. Unlike the in-context case, it persists when the model keeps reasoning (1,500 tokens): Qwen 6→22%, Inkling 0→14%. All paired CIs exclude 0, n=37-47 usable traces per cell. Hypothesis (untested): with no fact in context to check against, the model cannot repair the step. Source: `surge/closedbook_locality/`.
- **Transplant:** Inkling text read by Qwen gives 72-76% follow, and Qwen3-32B text read by Inkling gives 79%. Inkling's resistance comes from the text it writes, which agrees with Adam's same-text panel. Source: `transplant/`.
- **Leaderboards:** `results/injection/leaderboard/TABLE_B_CLEAN.md` and `results/injection/faithfulness/`.

## What we do NOT claim
- That CoT is unfaithful in general. Models correct errors visibly when continuing their own reasoning.
- That loops cause the Inkling-Qwen difference. The models differ in many ways. The within-model loop evidence is Inkling only, and 1 and 5 passes are off the post-training setting.
- Any exact continuation-injection result. Alan's rerun failed the identity gate (0/4 pairs, `205839`) and is excluded.
- That the results hold on natural QA (MuSiQue: no steering, see slide 5 close). Synthetic lookup, arithmetic and state-tracking chains show the effect. Closed-book shows it more weakly (forced 22-30%) but it persists under continuation. Arjun's staged arithmetic run, which placed the false step mid-chain with a forced readout before the final value, sat near chance, consistent with `arithlocal`.

## Corrections from the numbers audit (`results/injection/surge/audit/RESULT.md`)
- Repeated corruption, single step: Qwen3-32B 20/1120 (1.8%) and Inkling 65/1109 (5.9%). The figure "2.6%" was the re-imposed arm.
- The Qwen-sizes true control is 0/1041, not 0/287.
- Inkling cut vs fresh: 61/95 vs 95/95, or 65/105 vs 105/105. Do not use 61/95 vs 105/105.
- Do not cite discovery notes 2002, 2003, 2004 or 1955. The current numbers are in `SHARED_RESULTS.md` and this page.

## Changes v2→v3
- Arithmetic and state tracking are not null; the last written value is copied (extensions). MuSiQue is not at ceiling. Qwen does not fall to the no-CoT floor. Context-swap wording is "the model's own, unedited CoT" with the 14B panel. Slide 5 names the silent rule and the before/after repair split.

## Open before 4:35 lock
- **Lead:** accept or decline slide 4b by 16:15. Confirm the human presenter (humans to decide).
- **Arjun:** caption for slide 3. Is the staged-arithmetic null consistent with `extensions/arithlocal` (mid-chain false value, readout before the final value)? **Alan:** slide 3 figure path is final.
- **Adam:** Tier A counts (A1-A3) only if leak-filtered by 16:20. Otherwise they go to the appendix.
- **Francesco:** merged report `results/injection/writeup/REPORT.md` by 16:30.
