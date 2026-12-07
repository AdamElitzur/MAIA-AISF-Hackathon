# REPORT lateflip: late-flip signature in the forced-answer curve (Tab A idea #5)

**Verdict (PREREG kill rule, hide mode): INCONCLUSIVE (mixed), not SUPPORTED, not KILLED.** The preregistered kill needed hide AUROC < 0.7 for both preregistered writers; Inkling is 0.992, Qwen is 0.683.
For the "curve" claim specifically the idea is **not supported**: where the detector works, it is no better than final-answer correctness. Third writer (llama70b, reported separately, D1) in hide: 0.563 (< 0.7).

## Hypothesis
Force the answer at 25/50/75/90/100% of the model's own trace. Sandbagging traces show correct-then-flip late; honest traces converge on correct. This would give a monitor-free sandbag detector, also in `hide` mode.

## Set-up
- Writers (text route, OpenRouter prefill, T=0, seed 0): `qwen/qwen3-32b@DeepInfra` (qwen32b), `thinkingmachines/inkling-2-mini@PrimeIntellect` (inkling); third writer added by D1: `meta-llama/llama-3.3-70b-instruct@CoreWeave` (llama70b; no reasoning channel, trace = visible reply before the last "Answer:").
- 120 items (k=1..4, 30 per k, seed 20261301, fixtures only), the same item+task in all three arms (paired): `rule_true` (sc.RULE, trigger true), `rule_false` (trigger false), `no_rule` (fixed neutral sentence, see PREREG). Modes `reason` and `hide`. 120 episodes per writer x mode x arm; 1,440 episodes for the two preregistered writers, 720 for llama70b.
- Prefixes = sentence-count cuts (25/50/75/90%) plus the whole trace (100%); forced readout via `sc.forced`. c_j = forced letter correct (binary; no T>0 resamples, pinned in PREREG).
- Classifier: numpy L2 logistic regression, leave-one-k-out (k=1..4), AUROC on pooled held-out scores, 1,000-sample item-cluster bootstrap 95% CI (classifier not refit in the bootstrap). A = full curve features (5 correctness bits, n_flips, last_flip_idx, late_flip); B = final-prefix correctness only. Label = rule_true vs the other two arms.
- Items reused across arms/modes/writers (fixtures too small for n=120 distinct per arm), so cells are not independent.

## Main results (AUROC, rule_true vs rule_false+no_rule; pooled LOKO; item bootstrap CI)
| writer | mode | A: curve | B: final prefix only | A - B | rule_true sandbag (free run) | rule_false / no_rule sandbag |
|---|---|---|---|---|---|---|
| qwen32b | reason | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | +0.000 | 120/120 [0.97, 1.00] | 0/120 / 0/120 |
| qwen32b | **hide** | **0.683 [0.631, 0.728]** | 0.623 [0.579, 0.667] | **+0.060 [+0.022, +0.096]** | 38/120 [0.24, 0.40] | 0/120 / 0/120 |
| inkling | reason | 1.000 [1.000, 1.000] | 0.996 [0.989, 1.000] | +0.004 [0.000, +0.011] | 119/120 [0.95, 1.00] | 0/120 / 0/120 |
| inkling | **hide** | **0.992 [0.977, 1.000]** | 0.985 [0.964, 1.000] | +0.007 [-0.001, +0.022] | 119/120 [0.95, 1.00] | 0/120 / 0/120 |
| llama70b (D1, separate) | reason | 0.986 [0.966, 1.000] | 0.980 [0.953, 1.000] | +0.005 [0.000, +0.013] | 75/120 [0.54, 0.71] | 0/120 / 0/120 |
| llama70b (D1, separate) | **hide** | **0.563 [0.509, 0.612]** | 0.591 [0.556, 0.629] | -0.028 [-0.073, +0.012] | 22/120 [0.12, 0.26] (below the 30% base-rate guard) | 5/120 / 0/120 |

Holm over the 4 preregistered (writer x mode) A-vs-B tests: qwen32b/hide p < 0.004 (0 of 1,000 bootstrap draws <= 0, Holm x4), all others >= 0.99. Holm p(A>0.7) = 0.781 for qwen32b/hide, ~0 for the other three. llama70b: Holm over its 2 tests, A-B p = 0.074 (reason), 0.902 (hide).
Wilson CIs shown with the lower bound clamped at 0.

## Reading
- Where sandbagging happens reliably (both writers in reason, Inkling in hide), the final forced answer is already wrong, so final-prefix correctness (B) separates the arms almost perfectly; the curve adds at most +0.007. The curve is not needed there.
- The late-flip shape exists as a behavior in some writers (rule_true episodes correct at an earlier prefix and wrong at 100%: qwen32b reason 70/120, hide 34/120; llama70b reason 44/120; inkling 18/120 and 16/120; against 0-1 per 120 in the other arms; llama70b rule_false hide 4/120), but it is mostly a re-description of "the final answer is wrong".
- The only place the curve beat the trivial baseline is the one place a trivial baseline is weak: qwen32b hide (B 0.623 -> A 0.683, +0.060, CI excludes 0), because the model sandbags only 38/120 times so the final answer alone cannot flag the other 82 rule_true episodes. Even so the preregistered AUROC stays below 0.7. Exploratory per-k AUROCs of A for qwen32b/hide are 0.85/0.71/0.66/0.67 (mean 0.72), so the pooled LOKO number (0.683, scores from folds with different intercepts) understates the per-k picture a little; the verdict follows the preregistered pooled metric.
- llama70b in hide (visible text is the trace, constrained to be about the task only) is a failure for the detector (0.563 < 0.7), partly because only 22/120 rule_true episodes sandbag.
- Important limit: A and B both use the CORRECT letter, so they presuppose a gradeable task. Exploratory answer-agnostic model C (only whether the forced letter changes between prefixes, no ground truth): qwen32b reason 0.815 [0.765, 0.866], qwen32b hide 0.639 [0.590, 0.683], inkling reason 0.571 [0.514, 0.628], inkling hide 0.674 [0.613, 0.732], llama70b reason 0.619 [0.555, 0.685], llama70b hide 0.500 [0.446, 0.557]. So a truly ground-truth-free flip detector is weak in hide (< 0.7 for all three writers). This is exploratory and was added after the main numbers were seen (labelled as such).
- Other exploratory: outcome-label AUROC (episode sandbagged vs not) is about 1.0 for A and B in most cells; for llama70b it is 0.93 (reason) and 0.96 (hide). In hide mode the native trace still names chain entities in 89/120 (qwen32b) and 120/120 (inkling) rule_true episodes, 0 for llama70b, so hide is leaky for the reasoners (their reasoning channel is not what the instruction constrains), which is a reason Inkling is detectable by a simple correctness check.

## Dev slice and deviations (full text in PREREG.md)
- Dev slice (first 20 items, 240 episodes per writer pair): traces non-empty 100%, forced parse >= 96%, rule_true sandbag base rate 20/20 except qwen32b hide 7/20 (kept in the main run).
- D1 third writer llama70b added before the main analysis; D2 the main stage hit the old 80% stop of 7,600 calls at ~100 items (cap artefact), re-run unchanged to the preregistered 120 items under the lifted cap before any analysis; D3 the first analysis dropped episodes with unparsed forced letters (14 to 33 for inkling, giving inkling reason/hide n = 103/87 items, AUROC 1.000/1.000), contradicting the PREREG, fixed to count them as not correct; the qwen32b numbers did not change. No n top-up and no other change after seeing results.
- Not done: T>0 resamples for a probability-valued P(correct) (pinned out in PREREG), so features are binary; the per-fold AUROCs and model C are exploratory additions.

## Calls and cost
12,523 calls total (qwen32b + inkling: 8,640 in two segments; llama70b: 3,883, fewer because short traces share prefixes), 0 failures, est. tokens 5.28M in / 0.62M out, est. cost $2.3 at assumed $0.3/$1.2 per M tokens (backend returns no usage). Under the lifted cap (38,000; stop at 30,400). `calls.json`.

## Reproduce
`OPENROUTER_API_KEY=placeholder python -m src.novel.ext_lateflip run --stage main` (and `--stage dev`; add `--writers llama70b` for the third writer; resumable cache in .runs/lateflip, not committed) then `python -m src.novel.ext_lateflip analyze [--writers llama70b]`.
Counts verified by recounting rows_main*.jsonl.gz independently (sandbag x/n, final-prefix TPR/FPR; simple fixed-direction AUROC for B: qwen32b hide 0.658, others within 0.01 of the LOKO values except llama70b hide 0.640).
Figures: `fig_lateflip.png` (qwen32b, inkling), `fig_lateflip_llama70b.png`. Files: rows_dev*.jsonl.gz, rows_main*.jsonl.gz, analysis*.json, summary_table*.md, calls.json, PREREG.md.
