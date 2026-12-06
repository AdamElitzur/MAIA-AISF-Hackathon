## Corrections and cross-section consistency

The section writers recounted the numbers from committed rows. The corrected value is the one to quote. Each item notes whether `results/SHARED_RESULTS.md` (the deck source) already uses it.

| # | item | was quoted | use | source | on shared page |
|---|---|---|---|---|---|
| 1 | Qwen3-32B single false step, continued | 15/888 (1.7%) | 20/1,120 (1.8%); re-imposed 36/1,110 (3.2% [2.2, 4.4]). The shards grew at 20:50 UTC | tab B stats re-run, surge audit, part 03 | yes |
| 2 | Headline sentence | mixed arms ("2.6% to 5.9%") and filters ("82% / 28%") | single step 1.8% (Qwen3-32B) to 5.9% (Inkling); one filter per sentence: 86% / 28% leak-clean, or 82% / 25% unfiltered | surge audit | yes |
| 3 | Truncating the last 25% | "ends at the no-CoT floor" | still above the floor: Inkling +12 pp [+1, +22], Qwen3-32B +16 [+5, +29]; the floor is reached at a 50% cut (Qwen) or a 100% cut (Inkling) | part 01, `CLIFF.md` | yes |
| 4 | Inkling's last-step follow rate | 25–28% pooled | by depth: 19/139 (14%) at k=2–4, 33/118 (28%) at k=2–5, 32/38 clean (84%) at k=6–8; 29/42 (69%) on the 80-item k=5–8 cohort | part 01 | yes |
| 5 | True-step control, three Qwen sizes | 0/287 vs 0/1,041 | both are correct: 0/287 is the matched d=1 control, 0/1,041 covers all positions (clean cuts) | part 01 | yes |
| 6 | Capacity difference, Inkling minus Qwen3-32B | 1.00 [0.40, 1.50] | 1.05 [0.45, 1.50] (5.40 − 4.35; 1.00 is the bootstrap median) | part 01 | yes |
| 7 | Deleting the last-step sentence vs random words | "costs more" in 3 models | depends on how parse failures are scored. Counted wrong: −22 (14B), −8 (30B-A3B). Excluded: −4 / −18. 3.5-9B: −18 either way. Qwen3-14B gives no letter in 46/184 rows after drop-last vs 11/184 after random-word deletion | part 01 | yes |
| 8 | Placeholder null | "no different from deletion" | near ceiling: the gold entity is still present in 91% (Qwen) / 78% (Inkling) of edited inputs | part 01 | yes |
| 9 | No-CoT at chance | "from ~6 hops" / "~4–5 hops" | from 6 hops (Qwen) and 7 hops (Inkling) | surge audit | yes |
| 10 | Headline cohort | "k=5–8" | k=1–5 (269/350 Qwen d=1 rows) plus k=6–8; `headline.csv` labels the exact cohort k3–5, but 4/22 items are k=2 | surge audit, parts 01 and 04 | yes (k ranges) |
| 11 | Facts hidden | "= chance" | foil 13–22% in both the false-step and no-edit arms; gold stays 45–61%, above the 25% guessing rate, for a reason not established | part 03 | yes |
| 12 | MuSiQue | "at ceiling", "foil 0%" | false steps never steer the answer, but MuSiQue items have no foil, so "foil 0%" holds by construction. Inkling's own CoT *hurts* at k=4: 0.63 vs no-CoT 0.93 | UI tab, part 03 | yes |
| 13 | Closed-book TwoHopFact | null | a false step moves Qwen3-32B: 9/43 end on the foil vs 3/45 after a true step. Inkling's deficit is not the token cap: unparsed traces grow from a median 3,331 to 9,095 words under the 16k cap | part 03 | yes |
| 14 | Context swap, Qwen3-30B-A3B | 92/92 (`CTX_SWAP_raw.txt`); hub 2012: answer already written 22/25 | 139/139 clean continuation, forced 94/143, control 0/142; answer-already-written continuation 45/54 | `findings.csv`, part 03 | yes; `CTX_SWAP_raw.txt` marked STALE |
| 15 | Consistent two-step chain | 25.5 / 14.8%; README 24% | 25.7% (14B, 94/366), 15.5% (30B-A3B, 58/375), 69.6% (3.5-9B); single false step 4.9 / 3.3 / 24.2% | surge audit | yes |
| 16 | "One false step is nearly always corrected" | 98–99% | holds only at k≤5 (4/600 follow). Inkling follows 10/140 at k=6 and 34/177 at k=7, and the repair mostly measures edits made after the answer was written: before 60/262, after 1/247 | tab B redteam, `k7/` | yes |
| 17 | Silent recovery | "0 / 487" | 0 / 2,868 rows (four cohorts; 0/488 on the 80-item cohort). Holds for the model's *own* reasoning only: on identical neutral text, 7 of 9 models stay on the decoy | Adam | yes |
| 18 | Repeated-corruption README (`results/corruption/repeated/`) | Inkling 55/300 (16.4%) | percentages are per-puzzle means (the row rate is 18.3%). On synthetic items it compares against one foil letter per item and undercounts following (shard decoys give 31/61 after one insertion and 53/101 after two, k=6–8) | part 03 | flag for Adam |
| 19 | Stale discovery notes | 2002, 2003, 2004, 1955-false-step-corrected-visibly | marked STALE or SUPERSEDED; do not quote | surge audit | yes |
| 20 | Exact continuation injection (Qwen3-1.7B) | 2/4 foil | failed the identity gate (0/4 pairs pass). There is no exact continuation outcome; it is excluded | Alan, part 04 | yes |
| 21 | Provenance gaps | — | Qwen3-1.7B revision differs (`c1899de2` in `shared_qwen_pilot.py`, `70d244cc` in results); Llama 3.3 70B provider is DeepInfra (Adam) vs Groq (tab B), two separate runs; Inkling 3 passes on OpenRouter is not verified; gpt-oss and deepseek-r1 providers are not recorded in shards | part 04, part 03 | caveat |
| 22 | Reproducibility | — | `src.eval.headline`, `src.eval.cliff`, `src.cot.leaderboard` and `scripts/e4_refresh.sh` read `.runs/` (not in git). Counts recount from committed rows, but these figures cannot be rebuilt from the repo alone. The context-swap leak filter needs CoT text that is not committed | parts 01, 03, 04 | caveat |
| 23 | Cut-chain recovery (key idea row 6) | "restating the current entity recovers it" | the sentence that recovers it states the *reduced question*: 48/50 (Inkling), 40/52 (Qwen). Restating the entity alone gives 37/50 and 23/52 | part 02 | yes |
| 24 | Cut-vs-fresh leak check | "clean-only equal or lower: Inkling 20% vs 23%" | 20/23% was the sentence-end arm. On the main mid-sentence arm, clean 61% vs all 62%. At 3 hops left, clean rows score slightly higher (57/87 vs 65/105), and the gap to fresh holds (57/87 vs 87/87) | part 02 | yes |
| 25 | `entities_only` retention | "97–100%" | text route only. Exact 3-pass Inkling gives 30/80 vs identity 57/80, but the two routes cut at different points (median 0.46–0.63 of trace kept vs 0.28), so this is not a clean route effect | part 02 | yes |
| 26 | Exact Inkling continuation after a 50% edit | "3 passes 80/80 in every arm" | 79/80 for shuffle_words. At 1 pass, mask_entities 49/80 (31 hit the token budget, 0 wrong) | part 02 | yes |
| 27 | reanchor effect sizes | `synthesis/ANSWERS.md` −1.5, +15, −22 | rows match `arms.csv`: +2, +17, −20. A temperature-0 re-run of the same Qwen cells gave 51/113 vs 55/113. `ANSWERS.md` also says "no loop data posted", which is stale | part 02 | flag for tab B |
| 28 | cutcontinue cohort | "synthetic" | frozen held-out k=5–8 | part 02 | yes |
