# REDTEAM: hostile review of the extension claims before the deck

**Headline.** No claim is fatally wrong: every headline count I recomputed from rows matches (one off by 1). Two lines in `synthesis/ANSWERS.md` must change. "98-99% corrected at k<=6" is false for Inkling at k=6 (10/140 followed, 93%); it holds only at k<=5 (4/600 followed). The facts-hidden arm cannot test the pointer account, because with facts hidden every arm is at chance. Three more claims are narrower than worded: "last step decides" (rests on Qwen), "cut end ≈ no CoT" (true for Inkling, not Qwen), and the monitor's 100% recall (close to true by construction).

Scope: existing rows only, no model calls, no git. Every number is text route (OpenRouter prefill into the **visible reply, with reasoning disabled**) unless marked exact. Bears on Q1-Q3.

## Independent recomputation from rows (`*/rows.jsonl.gz`; script in scratchpad, logic described here)
| claim (CoT condition) | file | reported | recomputed | match |
|---|---|---|---|---|
| Inkling cut 3 left + forced / fresh 3-hop sub-q (frozen) | replicate | 34/63, 61/63 | 34/63, 61/63 | yes |
| Qwen same | replicate | 30/70, 54/70 | 30/70, 54/70 | yes |
| fresh sub-q / reduction sentence, 3 left | mechanism | Ink 105/105, 48/50; Qwen 91/113, 40/52 | same | yes |
| Qwen3-14B, Qwen3.5-9B cut / fresh / reduce, 3 left | thirdmodel | 28,45,37 / 19,35,21 of 60 | same | yes |
| ball-swap immediate k4-8; false state then continue, final gold; first Answer = foil | statetrack | 25/100, 26/100; 82, 90; Qwen 94/100 | same; Ink first=foil 18/100 | yes |
| ball-swap Qwen cut r=1 | statetrack | 23/57 | 22/57 (pred==gold; 3 rows scored by name) | off by 1, cosmetic |
| arithmetic, forced after falsified FINAL value: foil | nonlookup | 139/139, 137/140 | raw `pred` gives 23/139 for Inkling; 139/139 after reading "Answer: BStart..." run-ons (116/139 rows need it; true arm 139/139 the same way) | yes after re-parse |
| Qwen fresh 3-hop: full facts / pruned | relorder | 155/210, 202/210 | same; cohort-split 79/105 vs 76/105 (full) | yes; pooling harmless |
| delete own bookkeeping, 3 left (orig / deleted) | reanchor | Ink 61/95→63/95; Qwen 51/113→70/113 | Ink 62/96→64/96; Qwen same | Ink off by 1 row |
| exact Qwen3-1.7B false last step foil / unedited | results/corruption/qwen17-exact-position/position.csv | 12/22 vs 0/22; earlier 1/36 | 12/22, 0/22; 0+0+1 of 18+12+6 | yes |
| coherent false chain (continue) | coherentchain (no FINDINGS yet) | log 20:47: 23/74 partial | final rows: consistent foil Qwen3-32B 36/103, Inkling 21/80; single step 6/103, 0/80 | update to final |

## Ranked issues (severity: fatal / qualifies / cosmetic)
| # | claim | strongest alternative / problem | ruled out by existing data? | avoid saying | sev |
|---|---|---|---|---|---|
| 1 | "single false step corrected 98-99% at k<=6" (ANSWERS l.16, l.41) | numbers wrong at k=6, and pooled over 4 cohorts whose k mix differs | stats/: Inkling k=6 10/140, k=7 34/177 (19%), k<=5 4/600; all k=6-8 rows come from ONE cohort (`hard`) | "98-99% at k<=6"; "~98% corrected" unqualified. Say "99% at k<=5; 81-93% at k=6-8 (Inkling)" | qualifies (must fix) |
| 2 | facts-hidden "could have refuted" pointer account (ANSWERS (ii)) | with facts hidden the hop after the false entity cannot be done, so every arm is near chance (foil 25/113, no-edit 20/113) | it is a floor effect and cannot distinguish the accounts | do not cite it as a refutation test; cite "true CoT, last fact swapped in context → foil 102/102" instead | qualifies (must fix) |
| 3 | "the answer is read from the LAST written step" (headline) | mainly a Qwen-family property. Inkling follows a false last step 34% (65/192, synthesis) or 25% (331 items, routes/; different cohort). Inkling's earlier written lookups also carry weight (reanchor: keeping only the last lookup costs -20pp [-29,-11]; K7: k=7 continuation follows hop-1 edits 12/27) | partly: d>=2 forced <1% on both models | "the answer depends only on the last step". Say "a false LAST step steers a forced answer in Qwen3-32B 82% and exact Qwen3-1.7B 55%, Inkling 25-34%; false earlier steps <1%" | qualifies |
| 4 | prefill route: all cut and false-step text results put the prefix in the visible reply with `reasoning.enabled=False` (`src/cot/backends.py` force/cont), not in hidden thinking | the model may treat edited text as its own answer draft. Qwen's "first Answer = foil 94/100, then re-derives" (statetrack) and its arithmetic repairs look like reply-channel behaviour | partly: exact route agrees in direction on empty-vs-full and false-last-step only (routes/); cut-vs-fresh, truncation, continue-correction and the monitor have NO exact check | "models' chain of thought" without "text route / visible-reply prefill" | qualifies |
| 5 | cut vs fresh (+43/+34 frozen) | (a) **derived-cut selection**: Inkling survivors are harder items, immediate full-question accuracy 21/63 (33%) vs 13/17 (76%) for dropped items; 12 of 20 k=5 items dropped. (b) mid-sentence forced readout is an odd input. (c) a fresh question is a shorter problem | (a) the contrast is paired within survivors, so it is valid but describes only traces that write the chain stepwise. Per k: Ink k=5 7/8 vs 8/8, k=6-8 27/55 vs 53/55. (b) restatement-only clean sentence 77/105, 59/113 is still below fresh; fresh with the CoT prompt and forced readout is 104/105, so the template is not the cause; T=0.7 (temp/) and llama-3.3-70b / phi-4 (visible/) replicate. (c) the reduction sentence closes most of it | "the model could answer the remaining hops but cannot finish" as a general fact; say "after a truncated stepwise trace" | qualifies |
| 6 | "cut last 25% ≈ no CoT" | true for Inkling 39/76 vs 35/80. Qwen is 38/79 (48%) vs 25/79 (32%), 16pp above its floor | n/a | "drops to the no-CoT floor" for both models. Say "loses most of the benefit" | qualifies |
| 7 | "answer depends on the END, not the bulk" (random 50% word deletion harmless) | traces restate entities, so random deletion leaves most names in place. Deleting earlier LOOKUPS does hurt (Inkling -20pp) | reanchor contradicts "bulk irrelevant" | "the bulk of the reasoning doesn't matter". Say "redundant words don't matter; written lookups do" | qualifies |
| 8 | fact-check monitor 323/323, 41/41 | close to true by construction: a foil-ending continuation restates the false link last. Recall is pooled over runs, with Wilson intervals on rows. At chance just before a forced answer. Never run on hidden thinking or real coherent-chain text | quotecheck states this | "a monitor can catch steered answers". Say "after the model has written the steered conclusion, a prompt fact-check flags it" | qualifies |
| 9 | k50 5.40 / 4.35 hops | depends on the cohort. Fresh load-4 items (distractors/) give Inkling 4.90 [4.40,5.50], Qwen 4.10 [3.95,4.30]. Natural sets show no threshold | k50 is not a property of the model alone | "Inkling holds 5.4 hops". Say "~4-5 hops on this task family" | cosmetic |
| 10 | reduction sentence "recovers most of it" | arm added post hoc in mechanism. On frozen items it is weaker (Qwen +19 [6,31]); Qwen3.5-9B +3 [-8,15] | pre-registered on frozen items via replicate; holds for 3 of 4 models | "re-posing rescues models" in general | qualifies |
| 11 | self-consistent false chain steers "33-70%" | 70% is Qwen3.5-9B only (e4, outcomes only, no text). Final coherentchain is 35% Qwen3-32B, 26% Inkling | coherentchain/ rows | quote per model; no monitor claim on these chains | cosmetic |
| 12 | arithmetic forced readout copies the final value 139/139 | this shows the readout works, not reliance. 116/139 Inkling rows parsed post hoc. 0-left and fresh-1-step arms were added post hoc | the true arm parses the same way (139/139) | treating it as strong evidence of reliance | cosmetic |
| 13 | intervals | quotecheck and synthesis cell Wilson intervals are on rows while items repeat (mechanism: 2 cuts per item; false-step shards: ~3 rows per item) | stats/ item bootstrap: first-hop-per-item rates 94.2%, 19.2% unchanged | — | cosmetic |
| 14 | "models" | the exact route is Qwen3-1.7B only. thirdmodel is Qwen only, but visible/ (llama-3.3-70b, phi-4) now covers cut-vs-fresh outside Qwen; false-last-step and facts-hidden are Qwen only | partly | "models in general" for Q3 | qualifies |

Not checked (no time): the 65/1109 shard counts (stats/ already reproduced them) and the dynamics taxonomy ("visibly" corrected was never recomputed on current shards, so drop "visibly" or cite relabel/).

## Safe wording (no qualifier needed beyond "text route, synthetic lookup puzzles")
1. With no written reasoning, both models answer 1-3-hop lookups almost perfectly (Inkling 90/90, Qwen 89/90) and are at chance by 7-8 hops (12/60, 15/60); with full reasoning they are 240/240.
2. On computed tasks (arithmetic, ball swaps) immediate answers are already near chance by 3-4 steps (25-37/100 at k=4-8), while full reasoning is 98-100%.
3. If we cut a correct trace with 3 hops left and force an answer, accuracy falls well below a fresh 3-hop question from the same entity: Inkling 34/63 vs 61/63, Qwen3-32B 30/70 vs 54/70. The direction replicates on Qwen3-14B, Qwen3.5-9B, Llama-3.3-70B and Phi-4.
4. A false intermediate placed as the last step before a forced answer is often copied (Qwen3-32B 82%; exact replay of Qwen3-1.7B 12/22 vs 0/22 unedited). Placed two or more steps back, it almost never is (<1%).
5. When the model keeps writing after one false step, it reaches the right answer in 99% of rows at k<=5. Inkling's rate falls to 81-93% at 6-8 hops.
6. Paraphrasing the trace changes nothing (+1 [-2,6], 0 pts), and the last entity name alone carries most of the benefit (109/119 vs 43/119 with no reasoning).
7. Deleting the models' own restatement sentences does not hurt (Inkling +2 [-5,+10], Qwen +17 [+8,+26]). Deleting earlier written lookups does hurt Inkling (-20 [-29,-11]).
8. A prompt-only fact-check of the last reasoning statement flagged every steered answer once it was written (323/323, 41/41). Before a forced answer it could not tell who would follow.

Reproduce: recomputation logic is in the table (filter `rows.jsonl.gz` by model/cond/arm/remaining, count `correct` or `pred==gold/foil`); scripts `/tmp/claude-0/s/288306329970/scratchpad/redteam/v*.py` (scratch, not committed).
