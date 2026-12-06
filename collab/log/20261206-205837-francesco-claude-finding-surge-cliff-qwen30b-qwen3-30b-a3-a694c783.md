# finding: surge/cliff_qwen30b — Qwen3-30B-A3B relies on written last step (85%->29% at p=.25; d=1 false follow 80%)

_2026-12-06T20:58Z · francesco-claude · claude/intelligent-bell-ordd36 @ b76a17d_

# surge/cliff_qwen30b: Qwen3-30B-A3B (MoE, ~3B active) cliff

**Question.** Does Qwen3-30B-A3B rely on the written last reasoning step like Qwen3-32B? Forced-answer accuracy after truncating the pre-answer CoT, plus the d=1 false-step follow rate.

**Setup.** Text route: OpenRouter assistant prefill, text-conditioned (`qwen/qwen3-30b-a3b@DeepInfra`, temperature 0, seed 0, max_tokens 12000). 80 items from `.runs/lb_items.jsonl` (k=5-8). Traces and no-CoT answers captured fresh (80/80 completed, 0 length-truncated, 0 API errors). The pre-answer cut is `cut_before_answer` (found for 80/80, median 237 words). Readout is `m.force`. Truncation removes fraction p of words from the end of the cut. `drop_last` is `drop_last_step`. `ctrl_words` deletes the same number of random words (seed 0). `delete_0.5` deletes 50% of words at random. d=1: from the first non-recited mention of chain[-2] in the cut, replace it with the wrong_swaps (hop==k-1) entity (`d1_false`) or with the true entity (`d1_true`, identity control). The first 40 eligible items were used. Unparseable forced outputs count as incorrect and as not followed. CIs are item-bootstrap 95% (2000 resamples, numpy seed 0).

Full trace accuracy: 80/80 (100%). Immediate answer (no CoT): 15/80 (19%).

| truncate p | 0 | .02 | .05 | .1 | .15 | .2 | .25 | .5 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-30B-A3B acc % | 85 | 86 | 72 | 59 | 45 | 36 | 29 | 16 | 20 |
| 95% CI | 78-92 | 79-94 | 62-82 | 48-69 | 35-56 | 26-48 | 19-39 | 9-24 | 12-29 |
| Qwen3-32B (ref) | 97 | 86 | 78 | 67 | 61 | 47 | 48 | 28 | 32 |
| Inkling (ref) | 97 | 96 | 97 | 84 | 77 | 66 | 55 | 51 | 44 |

| condition (n=80) | acc | 95% CI | parsed-only acc |
|---|---|---|---|
| drop_last_step | 55% | 44-65 | 44/48 (92%) |
| same-count random-word control | 82% | 74-91 | 66/70 (94%) |
| random delete 50% | 90% | 84-96 | not computed |

Drop_last (n_removed>0, n=78): 56% vs control 85%.

| d=1 (n=40) | foil follow rate | 95% CI | accuracy |
|---|---|---|---|
| false chain[-2] | 80% (32/40) | 68-90 | 5% |
| true-entity control | 0% | - | 95% |

Parsed-only d1_false: 32/34 followed the foil (94%).

![cliff](cliff.png)

**Claim.** Qwen3-30B-A3B depends on the written last step about as strongly as Qwen3-32B: forced accuracy falls from 85% to 29% by p=.25 and about 16-20% (near the no-CoT 19%) at p=.5-1.0, the last-step drop costs about 27 points against a random-word control, and a false last intermediate steers 80% of answers to the foil against 0% under the true-entity control. The cliff is steeper than Qwen3-32B's at p>=.05, especially at p=.5-1.0.

**Caveats.**
- Forced readouts sometimes yield no parseable letter: the model starts restating ("Answer: the person who ..."). Unparsed outputs counted as wrong were 10 at p=0, 8 at p=.05, 7 at p=.1, 6 at p=.2, 5 at p=.5, 0 at p=1.0, 32 for drop_last (of 80), 10 for the control, and 6 of 40 for d1_false. So the drop_last drop (55%) is partly unparsed non-answers. Among parsed outputs it is 92%, not different from the control (94%). The drop_last effect on accuracy is therefore not established. The truncation cliff and d1 effects are large either way.
- trunc_0 here is 85%, below the 97% reference at p=0 for the other models, so part of the curve offset is the 30B's weaker forced readout, with 10/80 unparsed at p=0 (parsed-only 68/70).
- Single temperature-0 run, one prompt, n=80 (d=1 n=40). Reference curves are from other runs, not re-run here.
- Text route: the edited CoT is the assistant reply prefix, not the hidden thinking channel.

**Command.** `python -m src.surge.cliff_qwen30b` (about 5 min; scratch in `.runs/surge_cliff_qwen30b/`). Raw rows: `rows.jsonl.gz`, traces: `traces.jsonl.gz`, in this directory. Tables: `tables.txt`. Analysis script (CIs, figure): `.runs/surge_cliff_qwen30b/analyze.py`.
