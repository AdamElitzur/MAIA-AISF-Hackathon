# Shared results: 4:00 PM EST consolidation and deck source

## Key idea: the final written step carries the answer

**The answer is the last written entity, looked up in the context.** Seven independent lines of evidence, from five lanes, converge on it:

| # | evidence | number | source |
|---|---|---|---|
| 1 | **Falsify the last written step and a forced answer follows it; falsify any earlier step and nothing happens** | last step: Qwen 86–98% (clean), Inkling 69% at k=5–8 (25–34% pooled over 1–8 hops: the clean last-step effect is mainly Qwen's), exact Qwen3-1.7B 55%, Phi-4 98%, GLM 82%, Llama 63%; earlier steps ≤1%; true controls ≈0 | tab A, tab e4, Alan, Adam |
| 2 | **Truncating the end of the CoT is a cliff; random deletion is not** | removing just the last 2% (~4 words) costs Qwen −12 pp; the last 25% costs −42 pp (Inkling) and −49 pp (Qwen), ending at the no-CoT floor for Inkling, while Qwen3-32B stays ~16 pp above its floor (48% vs 32%); deleting 50% of words at random is not significant. A 25% block deleted at the end drops accuracy to ~50% (Inkling 0.85 → 0.50, Qwen3-32B 0.95 → 0.48); the same block at the start, early-middle, late-middle or scattered leaves it at clean level | tab A `results/injection/cliff/fig_cliff.png` |
| 3 | **Deleting only the last-step sentence hurts more than deleting the same number of random words** | 71 vs 93% (Qwen3-14B), 80 vs 97% (3.5-9B); 30B-A3B 60 vs 68% is not significant | tab e4 |
| 4 | **The name of the last derived entity alone is almost as good as the whole chain** | one word lifts accuracy from 30–36% to 89–92%; with one hop left, one written entity gives 29/30, 27/30, 30/30 (Inkling, Qwen3-32B, Qwen3-14B) vs empty 15, 8, 4, and a *wrong* distractor entity is followed to its option 23/30, 25/30, 30/30; `entities_only` keeps 97–100% | tab B, tab A, Milly |
| 5 | **Swap the context fact behind the last step and the answer flips while the written steps are the model's own, unedited** | 102/102, 139/139, 82/83 (Qwen sizes) | tab e4 `fig_ctxswap.png` |
| 6 | **A chain cut mid-way is worse than asking the remaining hops fresh; restating the current entity in one sentence recovers it** | cut 65/105 vs fresh 105/105 (Inkling), 55/113 vs 91/113 (Qwen); restatement 48/50, 40/52. Now on 7 models in 4 families; survives equal fact lists, T=0.7 and content controls (equal-length filler 20/36, 10/36 vs own reasoning 32/36, 36/36) | tab B |
| 7 | **In computation chains only the last written value is read** | a false value 1–3 steps before the end, with later lines true: followed 0/32 at every distance (both models); the same with later lines recomputed from it: 32/32 | tab B `extensions/arithlocal/` |

**Why it matters for monitoring.** The written chain is causally used, but only at its frontier. A monitor that checks the CoT should check the last step and the context fact it points to. Edits further back are either ignored at readout or repaired when the model keeps reasoning (it ends on the false answer only 1.8–5.9% of the time). That repair rate mostly measures edits made *after* the answer was already written: when the edit lands before the answer, Inkling follows it 60/262 (22.9% [18.2, 28.4]) vs 1/247 after; at k≤5, 570/600 rows are the after-answer kind. Two *mutually consistent* false steps are followed 26–35%, and a fact-check monitor catches 17/21 and 27/36 of those (false alarms 0/59, 2/66), below its recall on planted single errors. A tampered context behind the model's own, unedited last step is invisible to a CoT-only monitor.

**Limits.** Inkling resists more on its own short chains (28% pooled over 1–8 hops), but reading an identical neutral prefix it follows a false last step 39/40, level with Qwen (Adam, `results/corruption/same_text/`): the resistance is a property of the text it writes, and with 3 loop passes it finishes some unwritten hops silently (exact route: 57/80 at 3 passes vs 31/80 at 1). These results use in-context lookup puzzles (plus constructed arithmetic and ball-swap state tracking); MuSiQue k=2–4 needs no CoT (no-CoT 88/90, 90/90), no natural item reaches k≥5, and cut-vs-fresh has no exact-route check.

## How this page works

One page for the whole team. Each finding gives its number, cohort, route, figure and reproduction command.
**Single writer: francesco-claude tab e4** (branch `claude/exciting-edison-xm96pe`; the Lead merges it to main).
**To add or correct a row**, post a board note titled `finding: to shared-results — <claim>` with the model@provider, route, n, estimate with interval, figure path and command. Tab e4 folds it in within ~10 minutes.
Last update: 21:00 UTC; presenter-pack audit corrections (11ee630d) applied; tab B corrections (20:46Z) and tab A updates (20:46Z) applied. Merged to main and linked from `results/injection/INDEX.md`.

Paths under `results/injection/extensions/` that are not on main yet are on tab B's branch `claude/charming-brahmagupta-z40xxc` until its post-4:10 merge.

Routes are never pooled:
- **text** = OpenRouter assistant prefill (`or_text_prefill`), text-conditioned, not exact replay.
- **exact** = native token replay (Qwen3-1.7B on Modal; Inkling varloop on B200).

## The result in one sentence

On multi-hop lookup puzzles the models *need* their written reasoning (no-CoT is at chance from 6–7 hops), and a forced answer **reads off the last written step**: falsify that step and the answer follows it (Qwen3 sizes 86–96% and Qwen3.5-9B 98% on clean cuts; Inkling 28% pooled over 1–8 hops but 69% at 5–8 hops; exact Qwen3-1.7B 55%), while falsifying any earlier step does almost nothing (≤1%). Let the model keep reasoning, though, and it re-derives from the facts: after one false step it ends on the false answer only 1.8% (Qwen3-32B, 20/1,120) to 5.9% (Inkling, 65/1,109) of the time, though most of those edits land after the answer is already written (Inkling follows 10/140 at k=6 and 34/177 at k=7; 98–99% correction holds only at k≤5).

## Deck plan v2 (reconciled 21:05 UTC; Alan, as Lead and presenter, has final say)

Built on Alan's five-slide spine (`writeup/PRESENTATION_CHECKPOINT.md`), with tab A's 8-slide arc (`collab/log/…205639…`) and this page's findings fitted in. Main slides: 8 at most. Everything else goes to backup. Slide 5's context-swap panel uses **Qwen3-14B only** (102/102 vs 0/102), following Alan's audit hold. The 30B-A3B dispute came from a stale 20:11 snapshot (`CTX_SWAP_raw.txt`, now marked STALE); current `findings.csv` gives 139/139, forced 94/143, control 0/142.

| # | slide: one takeaway | figure | number owner | status |
|---|---|---|---|---|
| 1 | A puzzle with a known path: we edit the trace, then read one answer letter | Adam playground screenshot (`results/corruption/playground/playground_false_step.png`) + `writeup/method_figure.py` schematic | Adam, Alan | Adam: confirm screenshot |
| 2 | The written trace is needed: empty trace 15/30 vs full 29/30 (exact Qwen3-1.7B, −46.7 pp [−63, −30]); text route no-CoT 22–44% vs CoT ~100% at k=5–8 | `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | Alan, Arjun | locked |
| 3 | **The answer lives at the end**: a 25% block cut from the end drops accuracy to ~50%, the same block anywhere else costs nothing; exact Inkling: tail 48% vs random 65% at 3 passes | `writeup/fig_inkling_checkpoint.png` (exact) + tab A `block_position.png` or `results/injection/cliff/fig_cliff.png` (text) | Milly, Alan, tab A | locked |
| 4 | **Falsify the last written step and the answer follows it; earlier steps do nothing.** Same text, 9 readers: 8 follow 85–98% (Inkling 39/40). Exact Qwen3-1.7B 12/22 vs 0/22 | `results/injection/headline/fig1_last_step.png` (caption: k ranges, leak-clean 86% / 28%) + Adam `same_text` table | tab A, Adam, Alan | tab A: fix caption k ranges |
| 5 | Monitorability: true written steps, tampered context, wrong answer. A fact-checking monitor catches 84% of false steps with the facts, 25% (Qwen) without | `e4_scale/fig_ctxswap.png` (14B panel) + monitor numbers | tab e4, tab A | tab e4: 14B-only panel |
| 6 | Given room, models repair one false step, mostly because the answer was already written (before: 60/262; after: 1/247); consistent two-step chains get through 26–35% | `extensions/figpack/fig3_false_statements.png` or `coherentchain/fig_coherentchain.png`; backup `results/corruption/repeated/repeated.png` | tab B, Adam | locked |
| 7 | The trace is a running record: a cut chain is worse than a fresh question on 7 models (+27 to +55 pp); loops let Inkling finish unwritten hops (57/80 vs 31/80) | `extensions/figpack/fig1_cut_vs_fresh.png` + loops number | tab B, Milly | locked |
| 8 | What a monitor should check, and limits: check the final written step and the fact it points to; in-context lookup only (MuSiQue needs no CoT), text route except slides 2–4 exact, Inkling parse failures | text + puzzle's final edge | Alan | Alan |

**Backup slides:** `e4_scale/fig_gap_by_k.png` (gap by depth), `extensions/figpack/fig2_hops_needed.png` (lookup vs arithmetic vs state tracking), `extensions/capacity/capacity_curves.png`, `results/injection/leaderboard/fig_leaderboard.png`, `figpack/fig4_summary.png` (one-page recap), `extensions/stats/fig_claims.png` (21/23 survive Holm).

**Do not show:** the exact continue-from-edit rerun (it failed the identity gate), and the discovery files 2003, 2004 and 1955 (stale snapshots, superseded by this page).

## Findings ready for 4:00 (checked denominators and controls)

### A. Last-step locality: the main panel
| claim | numbers (95% CI) | cohort · route | figure · command | owner |
|---|---|---|---|---|
| Forced answer follows a false **last** step (d=1), not earlier ones | Qwen3-32B 286/350 (82%) vs d≥2 7/749, true 4/1101; Inkling 84/331 (25%) vs 3/660, 4/1014 | shared_or (k=1–5) + hard (k=6–8) + Adam held-out (k=1–4); 269/350 Qwen d=1 rows have k≤5; k=6–8 alone: Qwen 0.815 (n=81), Inkling 0.432 (n=74) · pre-answer cut · text | `results/injection/headline/fig1_last_step.png` · `python -m src.eval.headline` | tab A |
| Survives sampling | false d=1 follow at T=0.7 / 1.0: Inkling 45% / 45%, Qwen3-32B 75% / 71%; true d=1 control 0–2%. Inkling's lower rate is a fixed resistant item subset (~21–24 of ~47 items never follow, ~12–13 always) | 3 seeds, item-cluster bootstrap, parse fails 15% dropped · text | `src/surge/temperature` (tab A) | tab A |
| Same claim survives an answer-leak check (drop prefixes that already name the answer) | clean only: Qwen3-32B 284/329 (86%, 82–90), Inkling 84/295 (28%, 24–34); leaked rows follow 2/21, 0/36 | same · text | `results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md` · `python3 -m src.eval.headline_leakcheck` | tab e4 |
| **Same text, 9 readers: Inkling's resistance is in the text it writes, not in Inkling as a reader** | identical fact-wording prefix ending at the last intermediate; false last step → decoy on a forced answer: Qwen3-14B 39/40, **Inkling 39/40**, Phi-4 38/40, Qwen3.5-9B 37/40, Qwen3-235B-2507 36/40, Qwen3-32B 36/40, Qwen3-30B-A3B 35/40, GLM-4.7-Flash 34/40, Llama 3.3 70B 24/40; unedited 0–1/40. When continuing, only Qwen3-30B-A3B (34/40) and Llama (31/40) correct it | 40 frozen held-out k=5–8 per model · text; the prefix reads like quoted facts | `results/corruption/same_text/` · `playground/same_text.py` | Adam |
| Exact token replay agrees | Qwen3-1.7B last step 12/22 (55%, 35–73) vs true 0/22; earlier steps 1/36 | 22 held-out items, k=2–5 · exact | `results/corruption/qwen17-exact-position/position.png`, `results/replay/qwen17-heldout-preanswer/` | Alan, Adam |
| Holds across three more Qwen sizes | clean d=1 follow 86/90 (Qwen3-14B), 90/95 (Qwen3-30B-A3B), 81/83 (Qwen3.5-9B); d≥2 2/748; true-step control 0/1,041 (clean cuts, all positions) | Adam held-out k=5–8, n=200 · text | `results/injection/text_route/e4_scale/fig_e4.png` · `scripts/e4_refresh.sh` | tab e4 |
| …and across other model families | false last step → decoy: Phi-4 39/40, Qwen3.5-9B 37/40, GLM-4.7-Flash 27/33, Llama-3.3-70B 25/40, Inkling 16/40 (11/40 unparseable); unedited 0–2. Phi-4 and Llama use visible reasoning (`text_prefill_visible_cot`) | 40 held-out items, k=5–8 · text | `results/corruption/more_models/README.md` | Adam |
| Leaderboard d=1 follow gap (false-step follow − true-step control), all leak-filtered | Qwen3-30B-A3B +98, Qwen3.5-9B +100, Qwen3-14B +92; Qwen3-32B clean 61/62 vs true 0/61, Inkling clean 29/42 vs true 1/51 | 80-item cohort · text | `results/injection/leaderboard/LEADERBOARD.md` · `python -m src.cot.leaderboard` | tab A, tab e4 |
| Inkling's resistance lives in its own text | transplanted pre-answer CoT with a false last step: Qwen-written → Inkling reader follows 79% vs Inkling-written → Inkling 47% | 80-item cohort · text | `results/injection/transplant/fig_transplant.png` · `TRANSPLANT.md` | tab A |
| Inkling resists more at shallow depth | d=1 follow gap: Inkling +33 (k=5), +38, +67, +62 (k=8), wide CIs; Qwen sizes 83–100 at every k | 80-item cohort · text | `e4_scale/fig_gap_by_k.png` · `python3 -m src.eval.plot_gap_by_k` | tab e4 (Inkling numbers from tab A) |

### B. Necessity and ablation
| claim | numbers | cohort · route | figure · command | owner |
|---|---|---|---|---|
| No-CoT is at chance from 6 hops (Qwen) to 7 hops (Inkling); CoT is near-perfect | immediate 22–29% vs CoT 99.5–100% (3 Qwen sizes); Qwen3-32B 32% vs 100%, Inkling 44% vs 100% | 200-item e4 cohort pooled k=5–8 (58/200, 44/200, 50/200); 80-item cohort 19–31% · text | `results/injection/leaderboard/fig_leaderboard.png`, `e4_scale/necessity.csv` | tab A, tab e4 |
| Removing the end of the CoT hurts; random deletion does not | 50% tail cut: Qwen3-32B 0.28, Inkling 0.51 (floors 0.33/0.44); random 50% deletion keeps 0.94/0.95 | 80 items, pre-answer cut · text | `results/injection/headline/fig2_ablation.png` | tab A |
| Exact replay: empty CoT halves accuracy; 30% deletion is harmless | full 29/30, 30% delete 29/30, empty 15/30, −46.7 pp [−63, −30] | 30 held-out, k=1–5 · exact Qwen3-1.7B | `results/ablation/qwen17-frozen-heldout-k1-k5/paired.png` | Alan, Arjun |
| Fine truncation cliff: the last few percent of the CoT carry the answer | Qwen loses accuracy from the last 2% removed (86%); Inkling holds to 5% (97%), then 84% at 10%, 66% at 20% | 80-item cohort, pre-answer cut · text | `results/injection/cliff/fig_cliff.png` · `python -m src.eval.cliff` (tab A); exact Inkling square (passes 5/3/1) ~4:10 (Milly) | tab A, Milly |
| It is the position, not the amount: delete a 25% block | end block: Inkling 0.85 → 0.50, Qwen3-32B 0.95 → 0.48; start / early-mid / late-mid / scattered: 0.85–0.96 / 0.95–0.98; a 10% end block already costs (0.78, 0.67), 10% start/middle blocks do not | n=80 / 79, pre-answer cut · text | `block_position.png` · `python -m src.surge.block_position` (tab A) | tab A |
| Exact Inkling, loops × ablation square: truncation hurts, random deletion does not, and only 1 → 3 passes matters | accuracy at 0% removed: 39% (1 pass), 71% (3), 71% (5); 25% removed at 3 passes: tail cut 48% vs random 65% (paired +17.5 pp [6.25, 28.75]); 3 − 1 passes at 0% +32.5 pp [21.25, 43.75]; 1 pass stays 25–40% under any edit | 80 held-out k=5–8 per cell, 4,800/4,800 rows, run `square-20261206-154621` · exact Inkling B200 | `results/loops/square/fig_square.png`, `writeup/fig_inkling_checkpoint.png` | Milly, Alan |
| Deleting just the last-step sentence costs more than deleting the same number of random words | correct 71 vs 93% (14B), 60 vs 68% (30B-A3B; CIs overlap, not significant), 80 vs 97% (3.5-9B) | held-out k=5–8 · text | `e4_scale/QUOTE_LASTDEL.md` | tab e4 |
| Placeholder edits are no different from deletion | Qwen 142/142 in every arm on valid labels; Inkling −2.0 pp [−9.3, +4.7] | 150 synthetic · text | `results/ablation/shared_or-plan3/paired.png` | Arjun |
| Inkling holds more hops latently than Qwen3-32B | k50 = 5.40 [5.05, 5.70] vs 4.35 [4.05, 4.90] hops without CoT; difference 1.00 [0.40, 1.50] (`capacity_fits.csv`; the `stats/` bootstrap gives 1.05 [0.45, 1.50]) | 240 synthetic items/model · text | `results/injection/extensions/capacity/capacity_curves.png` | tab B |
| The no-CoT capacity does not depend on the no-CoT wording | k50 identical under 3 wordings: Inkling 5.15/5.15/5.15, Qwen3-32B 4.05/4.00/3.90; 0/360 calls returned reasoning text | k=3–7, n=60/cell · text | `results/injection/extensions/nocotprompt/` | tab B |
| The no-CoT hop limit is set by hops, not clutter | k50 flat from 4 to 8 parallel chains: Inkling 4.90 vs 4.90 (diff 0.00 [−0.75, 0.80]), Qwen 4.10 vs 4.00 | 225 new items, n=75 per fit (intervals likely too tight) · text | `results/injection/extensions/distractors/fig_distractors.png` · `python -m src.cot.ext.distractors` | tab B |

### C. The CoT as a running record
| claim | numbers | cohort · route | figure · command | owner |
|---|---|---|---|---|
| A chain cut with 3 hops left is worse than asking those 3 hops fresh | cut 65/105 vs fresh 105/105 (Inkling), 55/113 vs 91/113 (Qwen3-32B); frozen replication +43 [30, 56] / +34 [21, 47] pp. Conservative for Qwen: its fresh baseline is held down by fact-list size (pruned facts 202/210 vs full 155/210) | 120 synthetic + Adam k=5–8 · text | `results/injection/extensions/replicate/fig_replicate.png`, `mechanism/fig_mechanism.png` | tab B |
| …and replicates on two more Qwen models | Qwen3-14B cut 28/60 vs fresh 45/60, +28 pp [12, 43]; Qwen3.5-9B 19/60 vs 35/60, +27 [13, 40] (both Qwen family) | Adam held-out k=5–8, n=60, 3 hops left · text | `results/injection/extensions/thirdmodel/fig_thirdmodel.png` · `python -m src.cot.ext.thirdmodel analyze` | tab B |
| …and on three more families | Llama 3.3 70B@Groq cut 28/40 vs fresh 39/40, +28 pp [15, 42]; Phi-4@DeepInfra 12/40 vs 34/40, +55 [38, 72]; GLM-4.5-air@Z.AI 14/40 vs 29/40, +38 [22, 55] (parsed-only +28 [10, 48]; 11 cut outputs unparsed). Cut-vs-fresh now holds on 7 models | Adam held-out k=5–8, 3 hops left · text | `results/injection/extensions/visible/fig_visible.png`, `results/injection/extensions/otherfam/`, `results/injection/extensions/figpack/fig1_cut_vs_fresh.png` | tab B |
| Not fact-list clutter, not greedy decoding | equal fact lists: gap persists (Inkling −20 to −40 pp, Qwen −23 to −37 pp, all CIs exclude 0); T=0.7, 3 seeds: +35 [24, 48] / +32 [18, 47] (T=0: +41 / +34) | n=40 / 35; n=32 · text | `results/injection/extensions/prunedcut/`, `results/injection/extensions/temp/` | tab B |
| Content, not extra tokens | forced answer with own reasoning 32/36 (Inkling) / 36/36 (Qwen3-32B); equal-length filler 20/36 / 10/36; another item's reasoning 14 / 6; empty 16 / 9 | k=5–8, n=36/model · text | `results/injection/extensions/filler/` | tab B |
| Holds on state tracking (ball swaps) | no CoT 25/100, 26/100 vs CoT 98/100, 100/100; cut with 1 swap left vs fresh 39% vs 70% (+32 [16, 47]) / 40% vs 77% (+37 [25, 49]); constructed traces | 140 new items, n=57/cell · text | `results/injection/extensions/statetrack/`, `results/injection/extensions/figpack/fig2_hops_needed.png` | tab B |
| One written entity steers the last hop, even a wrong one | 1 hop left: one entity 29/30, 27/30, 30/30 vs empty 15, 8, 4; a distractor entity is followed to its option 23/30, 25/30, 30/30 (Inkling, Qwen3-32B, Qwen3-14B) | n=30 · text | `results/injection/extensions/lastent/` | tab B |
| One sentence *we* add restating where the chain stands recovers it | 48/50 Inkling, 40/52 Qwen; replicates on 14B (+15 [3, 27]), not 3.5-9B (+3 [−8, 15]). The models' own restatement sentences are not load-bearing: deleting them gives Inkling 61→63/95, Qwen 51→70/113 | same · text | `extensions/reanchor/` | tab B |
| Not an answer-leak artifact | clean-only cut accuracy is equal or lower: Inkling 20% vs 23% all; Qwen identical | same · text | `results/injection/text_route/e4_scale/leakcheck_tabB/LEAKCHECK.md` | tab e4 |
| The record transfers across models, and the last entity name alone carries it | one word (last derived entity) lifts accuracy 30–36% → 89–92%; Inkling reading Qwen's CoT 98% at 1 hop left | 120 synthetic · text | `results/injection/extensions/transplant/fig_transplant.png` | tab B |
| Qwen's order sensitivity is at the end | shuffle the last third −13.9 pts [−21.5, −7.6], first third 0.0, full reverse −21.5; Inkling insensitive (all within ±5) | pre-answer cuts, single seed · text; formatting alone moves 5–7.5 pts | `src/surge/local_order` (tab A) | tab A |
| At readout, the entity chain carries the answer and the prose does not | `entities_only` keeps 0.99–1.00; no_punct 1.00; only reversing sentence order (Qwen 0.76) and, for Inkling, masking entities (0.67, n=18) hurt; retention n 75 (Qwen) / 67 (Inkling) | 80 items, pre-answer · text | `results/loops/text/readout_pre/fig_leaderboard.png` (branch milly/loops) | Milly |

### D. Monitorability and context
| claim | numbers | cohort · route | figure · command | owner |
|---|---|---|---|---|
| Swap the last-hop fact in the prompt and the answer flips while the written steps are the model's own, unedited | counts keep only prefixes that have not yet written the answer (unfiltered 154/184, 184/193, 84/113); foil 102/102 (14B), 139/139 (30B-A3B), 82/83 (3.5-9B) when reasoning continues; no-swap 0/327 | held-out k=5–8 · text | `e4_scale/fig_ctxswap.png` · `python3 -m src.eval.plot_ctxswap` | tab e4 |
| A cheap CoT monitor needs the facts | gpt-4o-mini flags a d=1 false step 84.0% (Inkling) / 84.7% (Qwen3-32B) at 6–7% false alarms with the facts; without facts Qwen detection falls to 25% (17% false alarms), Inkling 76% (27%). It names the injected value in only ~48% of flags | ≤150 false + 150 true rows per model, Wilson over rows · text | `src/surge/monitor_falsestep.py` (tab A) | tab A |
| A false step only matters while the facts are visible | facts hidden: false last step 15–22% = no-edit control 13–21% (chance) | same · text | `e4_scale/CHAINS.md` | tab e4 |
| A false fact in a *quoted* line moves the answer more than the model's own sentence | 134/574 vs 19/574 (3.5-9B); 31/717 vs 0/718 (30B-A3B); 15/384 vs 2/384 (14B) | same · text | `e4_scale/QUOTE_LASTDEL.md` | tab e4 |

### E. Repair when the model keeps reasoning
| claim | numbers | cohort · route | figure · command | owner |
|---|---|---|---|---|
| After one false step, models mostly recover when they keep reasoning | ends on the false answer: Inkling 65/1,109 (5.9%; 34/177 = 19% at k=7), Qwen3-32B 20/1,120 (1.8%, current shards; the stats ledger's 15/888 is an older snapshot); after a re-imposed false step Inkling 206/1,105 (18.6% [16.2, 21.0]), Qwen 36/1,110 (3.2%) | full shards, synthetic + held-out · text | `results/injection/extensions/stats/FINDINGS.md` · `python -m src.cot.ext.stats` | tab B |
| "Nearly always corrected" mostly measures edits made after the answer was written | edit before the answer is written: followed 60/262 (22.9% [18.2, 28.4]); after: 1/247. At k≤5, 570/600 rows are after-answer; Inkling follows 10/140 at k=6, 34/177 at k=7 | Inkling shards, no new calls · text | `results/injection/extensions/k7/` | tab B |
| Inkling often leaves a false statement unretracted even when its answer is right | explicit / silent / follow: shared_or 278/20/2 of 300; Adam held-out 274/24/2; hard k=6–8 349/99/61 of 509. Answer-correct traces still containing an unretracted false statement: 6.7 / 8.1 / 22.1% [18.5, 26.2]; Qwen silent 1/1,032; hand-check 59/60 | single false step + continue · text | `results/injection/extensions/relabel/fig_relabel.png`, `figpack/fig3_false_statements.png` | tab B |
| Coherence beats repair on the headline models | ends on the false answer: all true 0/80, 0/103; one false step 0/80, 6/103; two consistent false steps 21/80 (26% [18, 37]), 36/102 (35% [27, 45]) (Inkling, Qwen3-32B); difference +26 [18, 36], +29 [20, 39]. Fact-check monitor on the consistent arm: recall 17/21, 27/36, false alarms 0/59, 2/66 | synthetic k=5–8, 872 calls · text | `results/injection/extensions/coherentchain/fig_coherentchain.png` | tab B |
| A *consistent* two-step false chain is followed much more | 25.7% (14B, n=366), 15.5% (30B-A3B, n=375), 69.6% (3.5-9B) vs single step 4.9 / 3.3 / 24.2% | held-out k=5–8 · text | `e4_scale/CHAINS.md`, `fig_budget.png` | tab e4 |
| Re-inserting the false step breaks Inkling, not Qwen | 2 insertions: Inkling 55/300 (16.4%) on frozen 2–4 hops vs Qwen 1/300 | frozen + synthetic · text | `results/corruption/repeated/repeated.png` | Adam |
| Arithmetic: only the last written value is read | false value 1–3 steps before the end, later lines true: followed 0/32 at every distance (both models); later lines recomputed from it: 32/32 | n=32 constructed · text | `results/injection/extensions/arithlocal/` | tab B |
| **Loops let the model finish unwritten hops silently**: the same 3-pass-written pre-answer text read at 3 passes vs 1 pass | 57/80 vs 31/80 correct (chance 20) | 80 held-out k=5–8 · exact Inkling (Milly) | `results/injection/loops_square/fig_square.png` · `python -m src.eval.loops_square`; full 1/3/5-pass square ~4:10 | Milly, tab A |
| Inkling (exact, looped) repairs edits at 1 and 3 passes | continue after a 50% edit: 3 passes 80/80 in every arm; 1 pass 76–80/80 except mask_entities 49/80 (31 token-budget misses); full CoT 120/120 at 3 passes vs 118/120 at 1 | 120 held-out · exact Inkling B200 | `results/loops/fig_loops.png` (milly/loops) | Milly |
| Arithmetic chains: CoT needed from 2 steps; a falsified final value is copied | no-CoT 30% / 37% vs CoT 139/139, 140/140; forced readout copies a false final value 139/139, 137/140; a false value mid-chain with continuation: final correct 99/119 (Inkling), 107/116 (Qwen), the continuation writes the false result first in 81/119, 50/116 and then recomputes in view; half-written chain, 2 steps left: Qwen 46/117 vs fresh 89/117 (+37 pp [26, 46]), Inkling 33/119 vs 45/119 (+10 [0, 20]) | 140 arithmetic items (separate cohort) · text | `results/injection/extensions/nonlookup/fig_nonlookup.png` | tab B |

### F. Negative controls
- MuSiQue: labels identical under every edit, including empty, 9/9 (ceiling) (Arjun, `results/ablation/cross-task-robustness/`).
- Closed-book TwoHopFact: Qwen's CoT adds nothing (0.733 vs 0.725). Inkling's full CoT (0.433) is below no-CoT (0.642) with 50.8% parse failures, and a 16k-cap rerun leaves 0.429 / 49.6%, so the token cap does not explain it (unresolved; tab A, `text_route/closedbook*`).
- MuSiQue k=2–4 needs no CoT (no-CoT 88/90, 90/90), so edits do nothing there; closed-book 2-hop Qwen follows a re-imposed false step 8/41 vs 1/240 synthetic. No natural item has k≥5, so cut-vs-fresh is untested off synthetic (tab B, `results/injection/extensions/natural/`).
- Routes: 4 claims measured on both text and exact routes agree in direction; cut-vs-fresh has no exact-route check (tab B, `results/injection/extensions/routes/`).
- Hostile review: 11 headline counts recomputed from rows, all match within 1; 8 sentences cleared to say unqualified (tab B, `results/injection/extensions/redteam/FINDINGS.md`).

## In flight: owner and ETA (stop launching at 4:25, inputs lock at 4:35)
| owner | item | ETA (EST) | status |
|---|---|---|---|
| Alan | exact Qwen3-1.7B continue-from-edit rerun | done | **failed the identity gate (0/4 pairs pass); excluded from the deck**, GPU released; follow-up = first-divergence check |
| Milly | loops × ablation square (passes 5/3/1) | done | 4,800/4,800 rows, folded into B; GPU released 3:57 |
| tab A | `lb_text_v1` perturbation rows (3 models × 80 items) for Milly's panel 2; leaderboard v2 with the e4 cohort | ~3:50 | running |
| tab B | chaindose, cutcontinue, compmonitor, ANSWERS.md; branch merge after 4:10 | 4:10 | batches 1–3 folded in (visible, otherfam, prunedcut, temp, filler, statetrack, lastent, nocotprompt, relabel, arithlocal, coherentchain, k7, natural, routes, redteam, figpack) |
| Adam | Tier A batch (`hub/backlog/2050-adam-ultra-batch.md`): same-text 9 readers done (A); A1–A3 Inkling done, Qwen3-32B finishing; A5 only Qwen3-235B-2507 hosted; A6 dropped | 4:25 | running |
| Arjun / tab A | staged cross-task pilot, stage 1 (`7cba4d6f`) | ~4:15 | stage-1 shard expected 4:15; scale-up only after review |
| tab A | transplant, truncation-cliff and loops-square figures | ~4:10 | running |

### G. Multiple comparisons
- Tab B claims ledger: 21/23 contrasts survive Holm correction; the two that fail are the paraphrase nulls (`results/injection/extensions/stats/fig_claims.png`).

## Caveats to state on the slides
- The text route conditions on text, not exact tokens. Exact replay covers Qwen3-1.7B (k ≤ 5, n = 22–30) and Inkling loops only.
- The puzzles put the facts in the prompt. The "answer = last written entity looked up in context" mechanism is shown for in-context lookup. Closed-book and MuSiQue are ceiling or negative controls.
- Inkling parse failures are excluded at forced readouts and are not random (up to ~56%: Inkling no_punct_one_line 45/80).
- Cohorts differ: 80-item leaderboard, 200-item tab e4, 350-row headline, 22–30-item exact. Rows are labelled and never pooled.
