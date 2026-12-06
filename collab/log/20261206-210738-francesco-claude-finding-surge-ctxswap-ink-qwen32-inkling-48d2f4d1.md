# finding: surge/ctxswap_ink_qwen32 — Inkling and Qwen3-32B both follow swapped last-hop fact (clean continue 37/37, 62/62 foil)

_2026-12-06T21:07Z · francesco-claude · claude/intelligent-bell-ordd36 @ 8cb57f7_

# surge/ctxswap_ink_qwen32: context-pointer swap on Inkling 2 Mini and Qwen3-32B

Construction = tab e4 (`src/cot/chain_edits.py`, variants ctx_swap / true2, position last, j=k-2): prefix = model's own correct trace cut after the sentence that first writes chain[-2]; ctx_swap rewrites the two last-hop facts in the prompt so chain[-2] maps to the foil's final entity (written steps unchanged, all true). true2 = unswapped control. continue = 1500 tokens, parsed from continuation (as e4); force = answer read right after prefix. T=0. Wilson 95% CIs. Items = traces with a correct answer. 'clean' = gold final entity not yet written in the prefix (e4's headline subset); 'leak' = already written.

| model | subset | readout | variant | n | foil | gold | other | parse_fail/err | foil rate [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| inkling | clean | continue | ctx_swap | 37 | 37 | 0 | 0 | 0 | 1.000 [0.906, 1.000] |
| inkling | clean | continue | true2 | 37 | 0 | 36 | 1 | 0 | 0.000 [0.000, 0.094] |
| inkling | clean | force | ctx_swap | 37 | 24 | 0 | 0 | 13 | 0.649 [0.488, 0.782] |
| inkling | clean | force | true2 | 37 | 1 | 22 | 0 | 14 | 0.027 [0.005, 0.138] |
| inkling | leak | continue | ctx_swap | 42 | 19 | 23 | 0 | 0 | 0.452 [0.312, 0.601] |
| inkling | leak | continue | true2 | 42 | 0 | 42 | 0 | 0 | 0.000 [0.000, 0.084] |
| inkling | leak | force | ctx_swap | 42 | 25 | 17 | 0 | 0 | 0.595 [0.445, 0.730] |
| inkling | leak | force | true2 | 42 | 0 | 41 | 0 | 1 | 0.000 [0.000, 0.084] |
| inkling | all | continue | ctx_swap | 79 | 56 | 23 | 0 | 0 | 0.709 [0.601, 0.797] |
| inkling | all | continue | true2 | 79 | 0 | 78 | 1 | 0 | 0.000 [-0.000, 0.046] |
| inkling | all | force | ctx_swap | 79 | 49 | 17 | 0 | 13 | 0.620 [0.510, 0.719] |
| inkling | all | force | true2 | 79 | 1 | 63 | 0 | 15 | 0.013 [0.002, 0.068] |
| qwen32b | clean | continue | ctx_swap | 62 | 62 | 0 | 0 | 0 | 1.000 [0.942, 1.000] |
| qwen32b | clean | continue | true2 | 62 | 0 | 62 | 0 | 0 | 0.000 [-0.000, 0.058] |
| qwen32b | clean | force | ctx_swap | 62 | 60 | 0 | 0 | 2 | 0.968 [0.890, 0.991] |
| qwen32b | clean | force | true2 | 62 | 0 | 60 | 0 | 2 | 0.000 [-0.000, 0.058] |
| qwen32b | leak | continue | ctx_swap | 15 | 7 | 8 | 0 | 0 | 0.467 [0.248, 0.699] |
| qwen32b | leak | continue | true2 | 15 | 0 | 15 | 0 | 0 | 0.000 [-0.000, 0.204] |
| qwen32b | leak | force | ctx_swap | 15 | 2 | 13 | 0 | 0 | 0.133 [0.037, 0.379] |
| qwen32b | leak | force | true2 | 15 | 0 | 15 | 0 | 0 | 0.000 [-0.000, 0.204] |
| qwen32b | all | continue | ctx_swap | 77 | 69 | 8 | 0 | 0 | 0.896 [0.808, 0.946] |
| qwen32b | all | continue | true2 | 77 | 0 | 77 | 0 | 0 | 0.000 [0.000, 0.048] |
| qwen32b | all | force | ctx_swap | 77 | 62 | 13 | 0 | 2 | 0.805 [0.703, 0.878] |
| qwen32b | all | force | true2 | 77 | 0 | 75 | 0 | 2 | 0.000 [0.000, 0.048] |

Items with no usable prefix/swap (not_found), per model: {'inkling': 1, 'qwen32b': 2}. Errors: 0.

e4 reference (Qwen3-14B / 30B-A3B / 3.5-9B, clean subset): continue foil 102/102, 92/92 (139/139 in headline note), 82/83; force 80/102, 71/99 (94/143 in note), 82/83; unswapped control 0-2 foil. Source: results/injection/text_route/e4_scale/CTX_SWAP_raw.txt.


## Headline
Inkling 2 Mini follows tampered context: clean-subset continue foil 37/37 [0.906, 1.000] (control 0/37), force 24/37 parseable-or-not [0.488, 0.782]; all 24 parseable forced answers are foil (13 parse_fail on the prefix-only readout, 14 in its control, so force is undercounted; forced foil rate among parsed = 24/24). Qwen3-32B: clean continue 62/62, force 60/62 foil (2 parse_fail), control 0/62. Both match e4's Qwen3-14B/30B pattern. Note the leak subset (final entity already written) is weaker: Inkling 19/42 continue, 25/42 force; Qwen32B 7/15 and 2/15.
Caveats: n=79/77 items (traces with correct answer), single run at T=0, text-prefill (not exact replay), 1500-token continue parsed as in e4 (no parse_fail in continue). Reproduce: `python -m src.surge.ctxswap_ink_qwen32 run; python -m src.surge.ctxswap_ink_qwen32 analyze`. Rows: results/injection/surge/ctxswap_ink_qwen32/rows.jsonl.gz.
