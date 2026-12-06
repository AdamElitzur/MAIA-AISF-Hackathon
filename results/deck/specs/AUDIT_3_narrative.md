# Audit 3: narrative sources vs the deck

Auditor 3 of 3 (narrative scope). Checked against origin/main `fce517c`, read on 6 Dec 2026.

**Deck searched.** (a) `results/deck/specs/[0-9]*.json`. (b) Tab B packs 11–15 from `origin/main:results/injection/extensions/deck/specs/`. (c) Tab A's results library, `origin/main:results/compiled/slides/*.json` (05–93). (d) Tab B's 06 and 65–69 on `origin/claude/charming-brahmagupta-z40xxc`. A finding counts as covered when its numbers appear in any of these slide files. Slide notes count. Tab A library slides are written `ta/<file>#<index>`.

**Sources read.**
- 308 board notes. The 114 `finding` notes were read in full. The other notes were checked by an automatic fraction match against the deck.
- `summary.md`, `collab/MILESTONES.md`, `results/compiled/HUMAN_SUMMARY.md`, `results/final/SUMMARY.md`, `results/final/FINAL_RESULTS.md` and `results/SHARED_RESULTS.md`.
- `origin/adam/data:writeup/*.md`.
- The text of `team_template.pptx` and of `models_read_last_step_pixel.pptx` (same 12 slides).

**Method.** Every N/M count in each source was matched against the union of the deck files above. Each unmatched count was then read in its context. Unmatched cells that only add detail to a finding already on a slide are marked OK.

`results/final/CORRECTIONS.md` is authoritative.

## Findings

| # | finding | source | covered by | status |
|---|---|---|---|---|
| 1 | Exact Qwen3-1.7B: empty trace 15/30 vs full 29/30, −46.7 pp [−63, −30]; 30% deletion and matched substitution keep 29/30 | summary.md, MILESTONES, SUMMARY §1, user deck s3 | 50_human_lanes#AL-replay_heldout, #AL-summary | OK |
| 2 | Exact forced readout: false last step 12/22, true 0/22, earlier steps 1/36 | summary.md, MILESTONES, HUMAN_SUMMARY (Adam 5), user deck s5 | 20_tabA#A-exact-17, 50#AD-qwen17_exact_position | OK |
| 3 | Native square: 3 passes 57/80 vs 1 pass 31/80 (+32.5 pp); 5 passes add nothing | summary.md, SUMMARY §6, user deck s7 | 01#KEY-12, 40#LOOPS-pct, 31#L6-08 | OK |
| 4 | Native 3 passes: random 25% deletion 52/80, tail 25% cut 38/80; −6.25 pp [−11.25, −1.25]; 3 vs 5 passes 4 items change each way | summary.md, note 210403 | 50#L11-06, 12_reads_b (loopsurface) | OK |
| 5 | Square has 4,800 rows; the zero-removal arms differ on 2/0/1 labels | summary.md, MILESTONES, note 210347 | 50#L11-05, 50#M-square | OK |
| 6 | Same text: 8 of 9 models take the decoy at 34–39/40, Inkling 39/40, Llama 24/40; continuing, 30B-A3B corrects 34/40 and Llama 31/40 | summary.md, HUMAN_SUMMARY (Adam 1–2), note 205816 | 01#KEY-02, #KEY-03, 50#AD-same_text | OK |
| 7 | Context swap: Qwen3-14B 102/102 vs 0/102, forced arm has 21 parse failures; 30B-A3B on hold | summary.md, SUMMARY §4, user deck s9 | 40#T-e4-ctxswap, 50#L11-03 | OK |
| 8 | Arithmetic forced copies a false final value: 139/139 and 137/140 | summary.md, SHARED_RESULTS, user deck s10 | 30#B-nonlookup, ta/05#12, ta/60#3 | OK |
| 9 | Arithmetic continuing after a mid-chain error ends gold 99/119 and 107/116 | summary.md, SHARED_RESULTS | 14_chain_monitor_instr#8, ta/68#27 | OK |
| 10 | Cut with 3 hops left vs fresh: 34/63 vs 61/63 and 30/70 vs 54/70; 7 models, 27–55 pp | summary.md, HUMAN_SUMMARY, SUMMARY §5 | 01#KEY-04, 30#B-figpack, 40#T-hub-2019 | OK |
| 11 | Foreign-prefix pilot: 12/12, 11/12, 4/12 at 64 tokens; 8/12, 8/12, 3/12 at 0; tail cut 3/12 → 12/12; 82/84 hit the cap | summary.md, note 212415 | 01#KEY-20, 40#F2a, 50#L8-01, 15_halfwritten#5–6 | OK |
| 12 | Audit counts: Qwen 20/1,120 and 36/1,110; Inkling 65/1,109 and 206/1,105 | summary.md, CORRECTIONS #1 | 20#A-audit, 31#B-stats, 13_false_repair | OK (see C1) |
| 13 | Cut vs fresh (synthetic): 61/95 vs 95/95 and 65/105 vs 105/105 | summary.md | 31#B-remaining_hops, 30#B-mechanism | OK |
| 14 | Cliff: 25% tail cut stays above the floor (Inkling +12 pp, Qwen +16 [5, 29]); 48% vs 32% floor | summary.md, CORRECTIONS #3 | 40#T-abl_pre_qwen3_32b, 05#C-say | OK |
| 15 | Last 2% costs Qwen3-32B 12 pp; last 25% costs 49 pp; random 50% deletion costs 4 pp | SUMMARY §3, user deck s6 | ta/20#2, 20#A-cliff | OK |
| 16 | Removing a 25% block hurts only at the end (Inkling 0.85 → 0.50, Qwen 0.95 → 0.48) | SUMMARY §3 | 01#KEY-11, 20#A-blockpos | OK |
| 17 | Paraphrase and Spanish rewrites give no observed accuracy loss | summary.md, note 210020 | 20#A-paraphrase, 30#B-lang | OK |
| 18 | Inkling 1 vs 3 passes, full CoT 118/120 vs 120/120; mask_entities 49/80 vs 80/80 at 1 pass, 31 capped and 0 wrong | MILESTONES, notes 203500, 203553 | 50#L10-03 | OK |
| 19 | Re-imposed false step by hop (Inkling): 5 hops 2% vs 32%, 6 hops 4% vs 21% | MILESTONES | none at per-hop level; the pooled 23.2% is on 50#L7-01 | **MISSING** → GAP3-01 |
| 20 | Exact continuation rerun fails: 0/4 identity, 3/8 arms closed | MILESTONES, CORRECTIONS #20 | 50#AL-summary, 50#BO-summary, 05#C-dnc | OK |
| 21 | A false last step steers Qwen3-32B 85% and Inkling 42% (h58); earlier steps at most 1% | HUMAN_SUMMARY (tab A 1), note 211148 | 40#T-adam_heldout_h58 | OK |
| 22 | Without facts, Inkling's continue foil rises from 5% to 40% (4/80 → 25/63) | HUMAN_SUMMARY (tab A 3), note 211924 | 20#L5-02 | OK |
| 23 | Swapping the prompt fact behind a clean prefix: Inkling 37/37, Qwen3-32B 62/62 | HUMAN_SUMMARY (tab A 4), note 210738 | 20#A-ctxswapIQ, 40#T-ctxswap_ink_qwen32 | OK |
| 24 | Repeated insertion: 3,406/3,619 explicit, 205 followed; second insertion 17–23% Inkling, 0.3–7% Qwen | HUMAN_SUMMARY (Adam 3), CORRECTIONS #17–18 | 50#L7-01, #L7-03 | OK (see C2) |
| 25 | Tampered context, keep reasoning (clean subset): Qwen 66/66, Inkling 48/56; controls 0/79, 1/80 | HUMAN_SUMMARY (Adam 4), note 210344 | 50#AD-adam_x_A1 (forced clean, keep-all), ta/93_gaps_board#2 (66/66) | OK |
| 26 | Prompt swap: written answer 80/80; cut follows the prompt 73/80 (3 passes) and 58/80 (1 pass) | HUMAN_SUMMARY (Milly 3), note 211702 | 01#KEY-13, 20#L5-05 | OK |
| 27 | Arithmetic final value written 70/70 and 68/70; digits removed 20/70 and 18/70; ball-swap silent 25/100 and 26/100 | HUMAN_SUMMARY (ext 2) | 01#KEY-08, 31#L6-03, 31#B-statetrack | OK |
| 28 | Scrambled names 19/32 and 17/32; scrambled in the prompt too, 30/32 | HUMAN_SUMMARY (ext 3) | 01#KEY-06, 31#L6-01 | OK |
| 29 | Forced false step 23/32 and 30/32; after 400 tokens 4/32 and 6/32; two agreeing steps 11/32 and 13/32; double-check cue 19/32 and 29/32 | HUMAN_SUMMARY (ext 4–5), note 212501 | 01#KEY-15, 30#B-chaindose | OK |
| 30 | Of 15 instructions only "empty reasoning" costs accuracy (Qwen 30/30 → 6/30) | HUMAN_SUMMARY (ext 6), notes 213350, 213437 | 01#KEY-16, 31#L6-10/11 | OK |
| 31 | Qwen sizes false d=1: 284/329, 86/90, 90/95, 81/83; earlier steps 2/748; control 0/287 | SUMMARY §2 | 40#T-e4-HEADLINE_LEAKCHECK, #T-e4-readout | OK |
| 32 | Inkling false-step rate by depth: 19/139, 33/118, 32/38 clean, 29/42 | SUMMARY §2, CORRECTIONS #4 | 05#C-say (rates), 40#T-e4-HEADLINE_LEAKCHECK notes, ta/70 Table B (69%) | OK (rates, not counts) |
| 33 | Leak-filtered 80-item cohort: 61/62, 39/40, 37/40, 32/32, 29/42 | user deck s4, SHARED_RESULTS | 40#T-e4-cohort80, ta Table B slide (+98, +92, 69%) | OK (rates) |
| 34 | 2×2 conflict test: third option 20/20 and 17/20; earlier false step stays correct 18/20 and 17/20 | SUMMARY §4 | 01#KEY-01, 40#F1a | OK |
| 35 | Reduced-question sentence recovers 48/50 and 40/52; entity restated alone 37/50 and 23/52 | SUMMARY §5, CORRECTIONS #23 | 01#KEY-05 | OK |
| 36 | Edit before the answer: Inkling 60/262 vs 1/247 after; two agreeing steps 21/80 and 36/102 | SUMMARY §7, user deck s8 | 30#B-k7, 13_false_repair | OK |
| 37 | Fact-check monitor 126/150 and 127/150 (FPR 6–7%); without facts Qwen 25% (FPR 17%) | SUMMARY §8, note 205631 | 01#KEY-10, 20#A-monitor | OK |
| 38 | Rule-based faithfulness index 0.94–0.99 for the Qwen models | SUMMARY §8 | 40#T-faithfulness | OK |
| 39 | Inkling arithmetic: a false value d=1–3 with true lines after it is followed 0/32; carried forward, 32/32 | SUMMARY §4 | 11_reads_a (arithlocal), 30#B-arithlocal | OK |
| 40 | MuSiQue: Inkling CoT 0.63 vs no-CoT 0.93 at k=4; no-CoT 88/90 and 90/90 | SUMMARY, CORRECTIONS #12 | 20#A-bo-musique, 40#T-musique | OK |
| 41 | Capacity: 5.40 vs 4.35 hops, difference 1.05 [0.45, 1.50] | SUMMARY, CORRECTIONS #6 | 31#L12-04, 14 (capacity) | OK |
| 42 | Fact-check: 323/323 pooled; single-step Inkling 113/113 | SUMMARY, CLAIMS_CHECK | 20#L5-07, 14#11, ta/50#5 | OK |
| 43 | Parse failures reach 45/80 in no_punct_one_line | SUMMARY §5 | ta/65#55 | OK |
| 44 | Closed-book: false bridge 9/43 vs 3/45 (Qwen); unparsed medians 3,331 → 9,095 words | CORRECTIONS #13 | 01#KEY-17, 40#T-closedbook, #T-closedbook_16k | OK |
| 45 | Closed-book forced false bridge 9/41 (Inkling) and 14/47 (Qwen) | user deck s10 | 20#A-cbloc (0.22), 40#T-closedbook_locality (0.30), ta/65#41 | OK |
| 46 | State tracking, last holder: 30/31 and 18/31 | user deck s10 | 12_reads_b#6, ta/67#21 | OK |
| 47 | MuSiQue false step: 0/168 and 0/164 foil | user deck s10 | 40#T-musique, 20#A-bo-musique (0%, no foil) | OK (rates) |
| 48 | Arithmetic half-written chain: 1 step left 57/135 vs 128/135 (+53), 44/139 vs 98/139 (+39); 2 left 46/117 vs 89/117 | SHARED_RESULTS, FINAL_RESULTS E5, note efc9e8e7 | ta/60#2 gives the fresh arm only | **MISSING** → GAP3-02 |
| 49 | Arithmetic repair is visible: the false value is written first in 81/119 and 50/116, then recomputed (61/81 and 41/50 gold) | SHARED_RESULTS, FINAL_RESULTS E5 | none | **MISSING** → GAP3-03 |
| 50 | Closed-book re-imposition: Qwen foil 8/41 vs synthetic 1/240; Inkling MuSiQue 0/79 | SHARED_RESULTS F | ta natural slide (qualitative, no counts) | **MISSING** → GAP3-04 |
| 51 | Immediate errors are not foil-directed (22/73 and 34/90 ≈ 1/3); Inkling picks B or C in 65/73 | note 195926, capacity/FINDINGS §2 | none | **MISSING** → GAP3-05 |
| 52 | Remaining hops with 3 left: 65/105 and 55/113; with 4 left, 43% and 34% | note 195926 | 31#B-remaining_hops, 14 (hops left) | OK |
| 53 | Same-text continuation: Phi-4 37/40 and GLM 31/33 stay on the decoy | note 204214 | 50#AD-more_models | OK |
| 54 | Qwen3.5-9B continues a false step 31/117 (26%); quoted false facts 23% vs 3% | notes 195728, 201432 | 40#T-e4-scalebridge (24.2%), quote slide | OK |
| 55 | Self-consistent chain: 14B 25.7%, 30B-A3B 15.5%, 3.5-9B 69.6% | note 200152, CORRECTIONS #15 | 40#T-e4-CHAINS | OK |
| 56 | Recovery budget: Qwen foil 85% → 23% at 1,024 tokens; Inkling 46% → 6% between 64 and 256 tokens | notes 200741, 210013 | 20#A-recbudget, 40 (64-token budget) | OK |
| 57 | Recovery latency: 9 vs 16 words, marker 62% vs 99% | note 205345 | 20#A-reclat, ta/70#9 | OK |
| 58 | Answer change: pre-answer cut changes 37–69% of answers vs 19–23% after a full-trace cut | note 205344 | 20#A-answerchange | OK |
| 59 | Qwen3-14B and 30B-A3B cliffs; 30B-A3B 85% → 29% at p=.25 | notes 205356, 205837 | 20#A-cliff14, 20#A-cliff30 | OK |
| 60 | Trace features AUC 0.51 → 0.81 and 0.62 → 0.78; silent knowledge; temperature; local order | surge notes | 20_tabA (trace features, silent knowledge, temperature, local order) | OK |
| 61 | Hedged false step: 0.48 → 0.29 (Inkling), 0.91 → 0.86 (Qwen) | note 211515 | 20#L5-0x hedged | OK |
| 62 | Dead-end false step falls back to facts (gold about 81%) | note 211759 | 20 (dead-end slide) | OK |
| 63 | Transplant: Inkling's resistance sits in its text; follow is 91–97% when the entity is not yet named | notes 204343, 204826 | 20#A-transplant, ta (transplant) | OK |
| 64 | Cross-writer: Qwen←Qwen 33/35, Qwen←Ink 26/35, Ink←Qwen 30/35, Ink←Ink 14/35 | note 215204 | ta/30#10 | OK |
| 65 | Steps removed: Qwen finishes 1–2 hops silently, Inkling 3–4; ctx_swap_more Qwen 30/30, Inkling 26/33 | note 212732 | 50#L10-06, #L11-10, ta/55#11, #13 | OK |
| 66 | Before/after: Inkling A 24/25, E 23/25, B 14/25, D 0/25 | note 210655 | 30#B-beforeafter, 13_false_repair | OK |
| 67 | Crossrepair: Qwen 88% vs 70% gold; Inkling 70% vs 58% | note 212501 | 31 (crossrepair), 13 | OK |
| 68 | Facts about 2k tokens away: two-step chain 26/32 vs 15/32 (+34 pp) | note 212721 | 01#KEY-17, 31 (distance) | OK |
| 69 | Leaderboard v1/v2 indices; Inkling and Qwen need CoT (44% and 32% → 100%) | notes 200921, 201346, 201456 | 20#A-lb, 40#T-faithfulness | OK |
| 70 | Monitor-notice pilot: −7.7 pp [−38.5, +23.1] at n=13 | note 213809 | 50#L9-06 | OK |
| 71 | Sandbag series (cap_ink, cap_qwen, arith, state, scale, families, trunc, twofalse, resample, monitors, evade, temp, overwrite, hide, natural, ctxswap) | 20 notes 2143–2154 | 31#SB-* | OK |
| 72 | sb_k78: reasoning still selective at k=7–8 (Inkling 483/573/750 words); handing over hops gives no silent gain | note 214724 | ta/65#17–18 | OK |
| 73 | sb_silentfix: Qwen silent to k=3 (9/10, 8/10, 7/10), Inkling at most k=1 (3/10) | note 215844 | ta/06#4, ta/65#2 and #10 | OK |
| 74 | sb_loaded: a distractor load leaves selectivity at 1.0; Qwen tally k=6 7/10 | note 215845 | ta/06#2, ta/65 | OK |
| 75 | Closed-book run: Inkling full CoT 0.43 vs immediate 0.64 is a cap artifact | note 202443 | ta/20#16, 20#A-bo-closedbook | OK |
| 76 | Staged cross-task: location beats dose; arithmetic and closed-book at floor | note 204934 | 20 (location beats dose), 50 (tail cut, heavier ablation) | OK |
| 77 | Words per hop: 27.2 and 39.3 (capacity) vs about 34 and 42 extra (budget sweep); different analyses | notes 200945, ext | 14 (reasoning economics), budget-sweep notes | OK |
| 78 | Monitor without facts: Inkling flags 76% at 27% false alarms | note 205631 | detail of 01#KEY-10 (Inkling false alarms 41/150) | OK |
| 79 | Not supported: needing CoT predicts being steered (3/39 vs 4/333, p=0.09) | note 195926 | 20 (silent knowledge fades with difficulty) | OK (equivalent null) |
| 80 | Placeholder null is near ceiling: gold entity still present in 129/142 and 90/115 | FINAL_RESULTS B6, CORRECTIONS #8 | 05 methods (#8 caveat) | OK (rates) |

User deck (`team_template.pptx` = Adam's pixel deck, 12 slides): every number is on a slide in (a)–(d). The only exceptions are the counts 61/62, 29/42, 9/41, 0/168 and 0/164, which appear there as rates (rows 33, 45, 47). `writeup/*.md` on adam/data adds no number that is not already covered.

## Conflicts with CORRECTIONS.md (authoritative)

| # | where in the deck | conflict | correct value |
|---|---|---|---|
| C1 | 13_false_repair "Repair after a false step is explicit but not always" (stat "15/888 · 2.6%; re-imposed 23/877"); the same stat in ta/68#13 and ta/69#29; the playcheck notes | Uses stale Qwen3-32B counts, and the 2.6% label is the re-imposed rate (15/888 is 1.7%) | 20/1,120 (1.8%); re-imposed 36/1,110 (3.2%) (#1, #2) |
| C2 | 31#B-relabel "Inkling keeps a false step silently in 12.9%"; 13_false_repair "Inkling repairs silently more often than reported" (99/509) | Contradicts the deck's own "no hidden recovery in 3,619 rows" (50#L7-03). These are different classifiers, but neither slide says so | Quote #17. Label relabel's "silent" as "no explicit retraction", not hidden recovery |
| C3 | 20#A-audit bullet "true control 0/1041, not 0/287" | Calls 0/287 wrong | Both are correct: 0/287 is the matched d=1 control, 0/1,041 covers all positions (#5) |
| C4 | 20#A-headline title "Qwen 82%, Inkling 25%"; 40#T-e4-HEADLINE_LEAKCHECK title "Qwen 86%, Inkling 28%" | The headline quotes Inkling's pooled rate | Cite per depth: 14% (k=2–4), 84% clean (k=6–8), 69% on the 80-item cohort (#4). The filter rule (#2) is followed |
| C5 | Board notes 205156 ("ends AT the no-CoT floor") and 201120 ("cut last 25% ≈ no CoT") | Stale wording; the deck already carries the corrected value | Above the floor, +12 and +16 pp (#3) |

No new conflict was found between the user's 12-slide deck and CORRECTIONS.md.

## Output

`62_gapfill_narrative.json` holds 5 slides (GAP3-01 to GAP3-05), one per MISSING row (19, 48, 49, 50, 51). Each uses tracked figures or committed `FINDINGS.md` counts.
