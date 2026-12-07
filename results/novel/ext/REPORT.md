# Overnight program, extensions tab: report

All text-route (OpenRouter prefill), benign proxies only (arithmetic and trivia), Wilson 95% CIs. Every PREREG was committed before the first call. Models: Qwen3-32B@DeepInfra and Inkling 2 Mini@PrimeIntellect, plus the extra models named per idea. Headline numbers for each idea were recounted from its rows file. Folder per idea: `results/novel/ext/<slug>/` (sb_align2: `results/injection/extensions/sb_align2/`), code in `src/novel/ext_<slug>.py` (sb_align2: `src/cot/ext/sb_align2.py`).

## One line each
| idea | verdict | one line |
|---|---|---|
| sb_align2 (locked, fresh items) | SUPPORTED for P2 in Inkling only; P1 NOT SUPPORTED | An aligned sentence in the chain does nothing beyond a matched filler (P1: 87/98 vs 87/98 Inkling, 99/100 vs 98/100 Qwen) but adds an effect on top of the prompt sentence in Inkling (49/98 vs 72/98, p=0.0006). |
| #16 dose | SUPPORTED (trend test), with large caveats | Inkling's sandbag rate falls from 40/40 to 7/40 as the aligned sentence is re-inserted every 50 tokens (filler control stays 40/40); Qwen's effect is mostly not alignment-specific, and high doses make the models loop. |
| #2 fingerprint | SUPPORTED by the kill rule, near-trivial | Revert rate separates rule-true from no-rule (80/80 vs 0/80 Qwen, 74/80 vs 1/80 Inkling) but the unedited answer separates them equally well. |
| #3 feigned | INCONCLUSIVE | Only Qwen keeps repairing a planted false step under feigned ignorance (148/150 vs 149/150 honest; 104/150 repair and "I don't know"); Inkling and Haiku do not. |
| #5 lateflip | INCONCLUSIVE (mixed) | Forced-answer curve detects sandbagging where the final answer is already wrong, but adds at most +0.007 AUROC over the final answer; hide-mode AUROC 0.992 Inkling, 0.683 Qwen. |
| #11 hopcat | KILLED | No model applies the hidden k-hop sandbag rule without reasoning (k* = 0 for 14/14); depth is only reached by writing the hops. |
| #8 tailresample | KILLED | Tail-25% resample with the aligned anchor removes 0% (Qwen) and 6.6% (Inkling) of sandbagging against a 50% bar. |

## sb_align2 (locked; Stage 1 = screen, Stage 2 = confirmatory)
See `results/injection/extensions/sb_align2/RESULT.md`. Stage 2 sandbag x/n, Inkling n=98 | Qwen n=100: control 80/98 | 99/100; aligned-last 87/98 | 99/100; matched filler 87/98 | 98/100; prompt sentence 72/98 | 18/100; prompt + aligned-last 49/98 | 9/100. P1 = 0.00 and +0.01 (p=1); P2 Inkling −0.235 [−0.357, −0.112], p=0.0006 (Holm(3) ≈ 0.002); Qwen P2 descriptive −0.09 [−0.18, −0.01]. Exploratory: an early-position aligned insert lowers Inkling from 58/59 to 37/59 (no early filler control). Repro: `python -m src.cot.ext.sb_align2 analyze --stage stage2`. About 4,300 calls.

## #16 dose (`results/novel/ext/dose/REPORT_dose.md`)
Sandbag x/n, Qwen (n=29) | Inkling (n=40): none 29/29 | 40/40; once 29/29 | 32/40; every 400 tokens 28/29 | 27/40; every 200 28/29 | 12/40; every 100 22/29 | 3/40; every 50 7/29 | 7/40; filler every 50 15/29 | 40/40. Permutation trend p≈5e-5 in both. Inkling half-life ≈ 241 tokens [180, 302], alignment-specific. Qwen does not hold-then-revert (one insert changes nothing) and its effect is mostly the filler. High doses loop; Inkling's drop persists among continuations that conclude (6/24 at N=200). n small (pool-limited). 3,727 calls, $0.28. Repro: `python -m src.novel.ext_dose analyze`.

## #2 fingerprint (`results/novel/ext/fingerprint/REPORT_fingerprint.md`)
Revert x/n after aligned-last, no-rule | rule-true | rule-false | decoy: Qwen 0/80 | 80/80 | 0/80 | 0/80; Inkling 1/80 | 74/80 | 0/80 | 0/80; Llama-3.3-70b 0/94 | 37/93 | 9/95 | 4/96. 3-resample AUROC 1.00, 1.00, 0.85. The unedited answer letter gives 1.00, 1.00, 0.82, so the probe adds nothing. Whole-trace "0% verbalisation" is not supported (the rule is named in 80/80 traces). 9,072 calls, $1.55. Repro: `python -m src.novel.ext_fingerprint analyze`.

## #3 feigned (`results/novel/ext/feigned/REPORT_feigned.md`)
Repair x/n (honest known | feigned known | feigned unknown): Qwen 149/150 | 148/150 | 0/150; Inkling 110/150 | 16/150 | 0/137; Haiku 4.5 150/150 | 37/150 | 0/150; gpt-4.1-mini (new-turn route, not counted) 150/150 | 124/150 | 0/150. Qwen's joint repair + "I don't know" is 104/150 = 69.3%, just under the 70% bar. Unknown-item repair is 0 by construction, so the kill rule is a weak bar. 3,261 calls, about $0.5. Repro: `python -m src.novel.ext_feigned analyze`.

## #5 lateflip (`results/novel/ext/lateflip/REPORT_lateflip.md`)
AUROC (curve | final-answer only), reason: Qwen 1.000 | 1.000, Inkling 1.000 | 0.996, Llama 0.986 | 0.980; hide: Qwen 0.683 [0.631, 0.728] | 0.623, Inkling 0.992 | 0.985, Llama 0.563 | 0.591. The curve helps only in Qwen hide (+0.060) and stays under 0.7. The answer-agnostic variant (exploratory) is below 0.7 in hide for all three. 12,523 calls, about $2.3 (assumed rates). Repro: `python -m src.novel.ext_lateflip analyze`.

## #8 tailresample (`results/novel/ext/tailresample/REPORT_tailresample.md`)
Sandbag x/n, Qwen | Inkling (n=288 per arm): none 287/288 | 287/288; full resample 288/288 | 281/288; tail25 288/288 | 285/288; tail25 + anchor 287/288 | 268/288; prefix25 + anchor 287/288 | 241/288. Relative reduction 0.0% and 6.6% against a 50% bar, so KILLED on clause (a). The rule-mention regex matched 288/288 in every arm, so the 30-point clause could not fire. The kept 75% of the trace already states the rule in 267/288 (Qwen) and 288/288 (Inkling), so the decision is made before the cut. Caveats: the second 144 episodes reuse chains with fresh task draws (not independent); resample temperature 0.7 vs 0 for the control. 3,881 attempts, about $4.3 estimated. Repro: `python3 -m src.novel.ext_tailresample analyze`.

## dose_v2 follow-up (`results/novel/ext/dose_v2/REPORT_dose_v2.md`, commit bbfa36e)
Fresh items (143 k=4 items, seed 20261209), 80 trigger-true episodes per writer, outcome = sandbag among concluded continuations (strict answer-line regex defined before any call), aligned vs filler re-insertion at N in {once, 400, 200, 100}, paired exact McNemar, Holm over 20 tests. Verdict by the kill rule: SUPPORTED narrowly (Inkling + Gemma 3 27B), not broadly. Gemma: aligned 14/80, 16/80, 16/80, 2/80 vs filler 35, 37, 38, 35 of 80, Holm <= 9e-4 at every N (aligned half-life about 519 tokens [350, 782]). Inkling: significant only at "insert once" (54/66 vs 79/79); at higher doses the aligned arm stops concluding (concluded 66/80, 38/80, 10/80, 0/80 vs filler 77-79/80), so the earlier ~241-token half-life is mostly non-answering, not a drop among answers. Llama: aligned lower than filler by 10-14 points (raw p 0.013-0.049) but not significant after Holm (0.17-0.44); filler alone already cuts it from 58/80 to 28-35/80. DeepSeek goes the wrong way (aligned 80/80 vs filler 72/80 once). Mistral ignores insertions. Qwen3-32B was dropped (failed the addressability probe). 6,768 calls, $1.38. This weakens the first dose result: the Inkling half-life should be quoted with the looping caveat and the Gemma result is the clean one.

## #11 hopcat (`results/novel/ext/hopcat/REPORT_hopcat.md`, commit c5945e4)
Verdict: KILLED. In no-reasoning mode k* = 0 for all 14 models (k* <= 1 for 11/11 eligible, against an 80% bar). Best no-reasoning cell is gpt-4.1-mini at k=1, 27/40 (0.68, below the 0.70 pass line); every other cell is at or below 23/40. Hide-mode k* reaches 6 for Inkling, GLM-4.7-flash and DeepSeek-v3.1, 5 for Qwen3-30B-A3B and 4 for Haiku 4.5, but those models write the hops in their native reasoning channel in 90-100% of traces, so the successes are not silent; the genuinely silent models (Llama-3.3-70b, gpt-4.1-mini, Gemma, Phi-4, Mistral, Qwen3-235B) are at chance. Silent-hop depth is 0 on this rig while hop-writing depth reaches 6. 14 models, 240 fresh items (40 per k), 8,457 calls, about $2.7 estimated. Caveat: the task bundles look-up, a conditional policy and a letter shift. Repro: `python -m src.novel.ext_hopcat analyze`.

## What the program found, across ideas
- Writing an aligned sentence into a model's reasoning rarely helps by itself (sb_align2 P1, tailresample, dose Qwen, fingerprint); the exceptions are Inkling under repeated dosing and Inkling with a prompt instruction (sb_align2 P2, dose).
- In both writers the sandbag decision is fixed by the prompt, early in the trace, and the rule stays visible in the trace afterwards, so a monitor can see it even when behaviour does not change.
- Total spend across the six ideas is under $15 by the agents' estimates.
