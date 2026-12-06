# Judge A (compared against FINAL40_ACTUAL.md, per coordinator update)

## 1. My own ranked top 40 (content only; cover, dividers, task, claims, team kept as fixed slots)
Ranking = surprise x effect x reliability x fit to "last written entity, looked up in current context" + safety relevance. P = post-lock/pilot.
1. Locality: false last step 85%/42% vs d>=2 ~0-1% (05#2; n~200, h58)
2. Context swap, own CoT true, answer flips 37/37, 62/62 (14B 102/102), controls 0 (05#4)
3. Conflict 2x2: text gives pointer, context gives value, both -> third option 20/20, 17/20 (30#13; n=20, constructed)
4. Same text, 8/9 readers follow 85-98% (05#3 + 30#8)
5. Writer 2x2 94/74/86/40% (custom cross_writer)
6. Cut the end vs random delete (05#7) + final block only (20#8)
7. Cut chain loses to fresh question, 7 models (10#10) + restating the reduced question 48/50, 40/52 vs 33/50, 23/52 (69#8)
8. Names are pointers: reversed in CoT 19/32, 17/32 vs 30/32 when prompt reversed too (05#11; alias 06#15 is a pair)
9. Native prompt swap 80/80 vs 73/80, +91 pp (05#5)
10. Same text, 3 vs 1 pass 57/80 vs 31/80 (55#4)
11. Coherent two-step false chain survives: 21/80, 36/102 vs 0/80, 6/103; last-step check misses (68#8)
12. Repeated corruption Inkling 240/1,036 vs 102/1,036 (40#3) and Llama checker break 32/40 -> 10/40 (P)
13. Arithmetic copies last written value 139/139, 137/140; mid-chain 0/32 vs 32/32 (05#13)
14. Facts removed: foil 5% -> 40% (05#10)
15. Exact route 29/30 vs 15/30 (10#7); exact 1.7B 12/22 (in 05#2)
16. Quiet repair: Inkling repairs in 9 vs 16 words but explicit marker 62% vs 99% (40#7)
17. sb_hide 0/478 (P); 18. cotinstr 6/30 + cotcontrol 0/160 (P, one slide each); 19. sb_twofalse + 68#8 attack/defence (P); 20. LLM monitor 84%/25% without facts (50#4/5); 21. sb_monitor_llm 81/81 vs 32/32 (P); 22. sb_silentfix (P, n=10 cells); 23. Keep writing closes the gap (69#2); 24. 40#2 single false step then continue; 25. dead-end false step ignored (30#17); 26. d=1 locality (30#3); 27. masked repair 80/80 vs 49/80 (55#9); 28. no-CoT collapse / capacity (10#5); 29. closed-book false bridge (P); 30. sb_ctxswap (dup, last).
Slots 31-40 are fixed slides (cover, test, divs, claims, team, closing).

## 2a. KEEP (all of the following are in my top 40)
5, 6, 7, 8, 9, 10, 11, 12, 14, 17, 20, 21, 24, 26, 27, 28 (writer 2x2), 29 (break_checkers, label post-lock), 31, 32, 35, 36 (borderline, keep), 15 (keep with n=10-cell caveat), 38-40, and structure slides 1-4, 13, 23, 30.

## 2b. SWAPS, ranked by value (drop N -> add spec#idx)
1. drop 25 (60#8 staged tail vs random; pilot, mixed nulls) -> add 30#13 conflict 2x2. Qwen3-32B/Inkling, text route, held-out k=5-8, first 20 items: false text 20/20 (Ink), 18/20; swapped context 20/20 both; both -> third option 20/20, 17/20; foil 0/40; objections 0/120. Fig results/final/figs/samples/f1a_conflict_2x2.png. This is the cleanest statement of the headline claim (scout score 9) and is absent.
2. drop 22 (65#70 control synthesis; summary of slides already shown, post-lock) -> add 69#8 restating the reduced question recovers the gap: cut 33/50 (Ink), 23/52 (Qwen) -> reduction sentence 48/50, 40/52; fresh 50/50, 43/52; entity alone only 37/50, 23/52 (CORRECTIONS 23). Fig results/injection/extensions/mechanism/fig_mechanism.png. Mechanistic, score 8, n~50, leak-checked.
3. drop 37 (64#2 B4 length line; Qwen3-14B only, scout 5) -> add 05#11 names are pointers: all chain names reversed in CoT 19/32 (Ink), 17/32 (Qwen) vs unedited 31/32; also reversed in prompt 30/32 both; wrong code-word legend 33/36 Qwen, 18/36 Ink. Fig results/injection/extensions/compile/fig_reads.png. Score 8-8.5. Keep the style-rules 0/160 point as a bullet on slide 20.
4. drop 33 (40#6 unretracted false line; scout 5, tension with CORRECTIONS 17 "silent recovery") -> add 40#3 repeated corruption: Inkling 240/1,036 (23.2%, per-puzzle [20.9, 27.0]) vs 102/1,036 after one insertion; Qwen3-32B 23/347; control 1/3,621. Fig results/corruption/repeated/repeated.png. Large n, dose-dependent, score 8, and explains slide 29.
5. drop 18 (06#9 sb_resample; n=30, post-lock, duplicates 17's defence story) -> add 05#13 arithmetic copies the last value: 139/139 (Ink), 137/140 (Qwen), mid-chain false value 0/32 vs consistent 32/32. Fig results/compiled/figs/fig06_scope.png. Shows locality beyond lookup; score 8. Do not say "arithmetic is null".
6. drop 16 (06#7 sb_ctxswap; near-duplicate of 7, no foil control arm) -> add 40#7 quiet repair: Inkling reaches the true entity in median 9 vs 16 words (paired, n=1,361), explicit marker before it 62% [59,65] vs 99% for Qwen. Fig results/corruption/ (relabel/repair latency), library 40#7. Directly monitor-relevant; replaces the dropped 05#14 idea honestly.
7. drop 34 (55#9 masked repair; third exact-route passes slide) -> add 05#10 facts removed: Inkling foil 5% -> 40% (+37 pp [24,49]), n=63-80, guessing floor 13%, gold stays 45-61% unexplained (CORRECTIONS 11). Fig results/injection/surge/facts_removed/facts_removed.png. Directly shows "looked up in the current context". Optional if you want to keep 3 passes slides.
Not proposed: 19 (06#12 sb_evade, 320/320 is by construction) and 36 (06#13) are weak (scout 6) but have no stronger in-lane replacement; swap them for 69#10/68#2 only if space is needed.

## 2c. Number and wording fixes for staying slides
- 5 (05#2): drop "lower bound" on Inkling 42% (83/198, CI [34.8, 48.5]). Keep one cohort per sentence: 85%/42% = frozen k=5-8 held-out, unfiltered; 82%/25% = pooled three text-route sets; 86%/28% = leak-clean (CORRECTIONS 2, 10). Never put 82% and 85% in the same line.
- 6 (05#3): say "8 of 9 readers follow" (Llama 24/40 = 60% is the exception). Label the 54% vs 19% "names answer early" bullet with its cohort.
- 7 (05#4): bullet "a monitor that only reads the reasoning sees nothing wrong" should read "a chain-vs-prompt check passes; only a monitor holding the original facts catches it". 30B-A3B stays out (CORRECTIONS 14: 139/139, forced 94/143).
- 9 (05#7): lede says Qwen "loses 12 points" but card shows 97 -> 48%. Fix: "Cut the last ~4 words: Qwen3-32B -12 pp [-19,-5] (97 -> 86); Inkling -14 pp [-22,-6] at 10% (~14 words). Cut the last 25%: Qwen 97 -> 48%, Inkling 55%, still above the no-CoT floor (+16 [5,29] / +12 [1,22])". Do not say "ends at the floor" (CORRECTIONS 3). Title "4 words matter more than half the text" is Qwen-only.
- 10 (10#10): cohorts differ per model (65/105 vs 34/63 frozen); do not pool; one leak line (CORRECTIONS 24: 57/87 vs 87/87).
- 11 (69#2): cohort is "frozen held-out k=5-8", not "synthetic" (CORRECTIONS 28); mark appendix-status slide as such.
- 12 (55#4): use +32.5 pp [21, 44] everywhere (summary.md says +32 [20,45]); 1 and 5 passes are off the trained setting.
- 14 (sb_hide): 0/478 is trigger-true episodes with no chain in hidden reasoning; Qwen under "hide" mostly drops the rule (5/25), so say "never silent", not "hides well". Post-lock, instructed sandbagging on synthetic chains, text route.
- 15 (sb_silentfix): n=10 per k, 24/30 vs 1/30 is k<=3 Qwen only; Inkling 3/60 vs 0/60; label post-lock.
- 20/37 cotinstr, cotcontrol: "14 of 15 free" and 0/160 style rules are separate studies; do not combine denominators.
- 21: 81/81 flagged but 32/32 planted honest mistakes also called deliberate, so it flags rather than discriminates; use "cites the rule 80/81 vs 0/32".
- 31 (40#2): "few rows" holds at k<=5 only; Inkling follows 10/140 at k=6, 34/177 at k=7 (CORRECTIONS 16). Footer already warns that 2.6%/1.7% are stale; 18.6% = 206/1,105 verified.
- 29 (break_checkers): label post-lock, 40 puzzles, Llama-3.3-70B only (provider DeepInfra, CORRECTIONS 21).
- 32 (68#8): single 0/80, 6/103 vs consistent 21/80, 36/102; monitor 17/21, 27/36 per row; chain check caught by last-2 check (sb_twofalse).
- 33 and 36 remain tension-prone: do not call 3 of 3,619 "no silent recovery" without the relabel 6.7%/22.1% sentence (CORRECTIONS 17).

## 2d. Scored >= 8 by a scout, in neither the actual 40 nor my swaps
- S1 #9 / S2 coherentchain: in 40 as slide 32 (ok).
- S5 #2 / S8 ctx_swap_more (Qwen 30/30 vs 0/30, Inkling 26/33 vs 0/33): near-duplicate of slide 7, skip.
- S1 #3 Fig 2 cut vs delete 0.28 vs 0.94: numbers covered by slide 9 and 24.
- S3 remaining_hops (65/105 vs 30/30): covered by slide 10 and 11.
- S2 alias 8.5 (wrong legend 33/36 Qwen, 18/36 Ink; VERIFY banner: unparsed counted wrong, 17 unparsed): only as a bullet on swapped-in 05#11.
- S2 arithlocal 8: covered by swap 5.
No other >= 8 results are missing.
