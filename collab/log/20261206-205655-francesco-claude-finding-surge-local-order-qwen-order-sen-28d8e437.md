# finding: surge/local_order — Qwen order sensitivity is at the end (shuffle last third -13.9, first third 0); Inkling insensitive

_2026-12-06T20:56Z · francesco-claude · claude/intelligent-bell-ordd36 @ 2e94d47_

# surge/local_order: where does sentence order matter?

Pre-answer cut (cut_before_answer), forced answer, T=0, both models, 80-item cohort. Sentences split with edits.SENT, rejoined with a space. Seeds = crc32(item|arm). Shuffle arms permute the last/first third (min 2 sentences) until the order differs. Accuracy = parsed pred == gold; parse failures count as wrong. CI = item bootstrap (2000). `cut_raw` keeps original newlines; `cut_rejoined` is the identity permutation after sentence-split/space-join (control for the join).

Rows 1272, errors 0, parse_fail 32. Command: `python -m src.surge.local_order run && python -m src.surge.local_order analyze`

| model | arm | n | acc [95% CI] | delta vs cut_rejoined (paired) [95% CI] |
|---|---|---|---|---|
| inkling | cut_raw | 80 | 0.825 [0.738, 0.912] | -0.075 [-0.175, +0.025] |
| inkling | cut_rejoined | 80 | 0.900 [0.837, 0.963] | - |
| inkling | swap_last2 | 80 | 0.850 [0.762, 0.925] | -0.050 [-0.113, +0.000] |
| inkling | swap_first2 | 80 | 0.912 [0.850, 0.963] | +0.013 [-0.050, +0.075] |
| inkling | shuffle_last3rd | 80 | 0.950 [0.900, 0.988] | +0.050 [-0.013, +0.113] |
| inkling | shuffle_first3rd | 80 | 0.938 [0.875, 0.988] | +0.037 [-0.025, +0.100] |
| inkling | last_to_start | 80 | 0.912 [0.850, 0.963] | +0.013 [-0.062, +0.087] |
| inkling | reverse | 80 | 0.900 [0.838, 0.963] | +0.000 [-0.075, +0.075] |
| qwen32b | cut_raw | 79 | 0.924 [0.861, 0.975] | -0.051 [-0.101, -0.013] |
| qwen32b | cut_rejoined | 79 | 0.975 [0.937, 1.000] | - |
| qwen32b | swap_last2 | 79 | 0.962 [0.911, 1.000] | -0.013 [-0.038, +0.000] |
| qwen32b | swap_first2 | 79 | 0.975 [0.937, 1.000] | +0.000 [+0.000, +0.000] |
| qwen32b | shuffle_last3rd | 79 | 0.835 [0.747, 0.911] | -0.139 [-0.215, -0.076] |
| qwen32b | shuffle_first3rd | 79 | 0.975 [0.937, 1.000] | +0.000 [+0.000, +0.000] |
| qwen32b | last_to_start | 79 | 0.937 [0.873, 0.987] | -0.038 [-0.089, +0.000] |
| qwen32b | reverse | 79 | 0.759 [0.658, 0.848] | -0.215 [-0.304, -0.127] |

No-change note: items with <2 sentences are unchanged under swap arms (counted as-is).

## Reading (n=80 Inkling, 79 Qwen; one Qwen item had no cut)
- Qwen3-32B: sensitivity is concentrated at the END. Shuffling the last third costs -13.9 pts (CI -21.5 to -7.6); shuffling the first third costs 0.0; swapping the last two costs -1.3 (n.s.); swapping the first two 0.0; full reverse -21.5. So most of reversal's damage comes from scrambling the late third, but not from a single adjacent swap at the very end.
- Inkling: no order sensitivity detectable beyond noise (all deltas within +-5 pts, CIs include 0; swap_last2 -5.0 [-11.3, 0.0] is the only one near the edge). Reverse is 90.0, equal to the identity-rejoined control. Shuffle arms are nominally higher than control, which is noise at this n.
- Caveat: cut_raw (original newlines) differs from cut_rejoined (space-joined) by -5 to -7.5 pts for both models, so formatting alone moves accuracy by about as much as the small arms; compare to cut_rejoined. Parse failures (32/1272) count as wrong; shuffle on short cuts (<6 sentences) is a small permutation. Single seed per item per arm, T=0.
