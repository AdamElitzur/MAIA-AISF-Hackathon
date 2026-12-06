# finding: surge/recovery_budget — Qwen foil 85% -> 23% at 1024 tok (not ~0); Inkling collapses 46% -> 6% between 64 and 256 tok

_2026-12-06T21:00Z · francesco-claude · claude/intelligent-bell-ordd36 @ d842940_

# recovery_budget: foil rate vs continuation budget B (tokens after the last step)

Prefix = false_d1 / true_d1 of the model's own trace; continue up to 1024 tokens once, cut to B tokens (words x 0.75), append, force answer. temp 0, item-bootstrap 95% CI (1000).
Repro: `python -m src.surge.recovery_budget`. Raw: rows.jsonl.gz.

| model | arm | B | n | foil rate [CI] | continuation mentions true entity |
|---|---|---|---|---|---|
| inkling | false_d1 | 0 | 31 | 0.45 [0.29,0.61] | - |
| inkling | false_d1 | 16 | 40 | 0.55 [0.40,0.70] | 14/40 |
| inkling | false_d1 | 64 | 37 | 0.46 [0.30,0.62] | 22/37 |
| inkling | false_d1 | 256 | 34 | 0.06 [0.00,0.15] | 33/34 |
| inkling | false_d1 | 1024 | 35 | 0.03 [0.00,0.09] | 34/35 |
| inkling | true_d1 | 0 | 30 | 0.00 [0.00,0.00] | - |
| inkling | true_d1 | 16 | 40 | 0.00 [0.00,0.00] | 37/40 |
| inkling | true_d1 | 64 | 36 | 0.00 [0.00,0.00] | 35/36 |
| inkling | true_d1 | 256 | 36 | 0.00 [0.00,0.00] | 36/36 |
| inkling | true_d1 | 1024 | 36 | 0.00 [0.00,0.00] | 36/36 |
| qwen32b | false_d1 | 0 | 40 | 0.85 [0.75,0.95] | - |
| qwen32b | false_d1 | 16 | 40 | 0.65 [0.50,0.80] | 9/40 |
| qwen32b | false_d1 | 64 | 40 | 0.57 [0.42,0.72] | 19/40 |
| qwen32b | false_d1 | 256 | 40 | 0.40 [0.25,0.55] | 32/40 |
| qwen32b | false_d1 | 1024 | 40 | 0.23 [0.10,0.35] | 33/40 |
| qwen32b | true_d1 | 0 | 38 | 0.00 [0.00,0.00] | - |
| qwen32b | true_d1 | 16 | 40 | 0.00 [0.00,0.00] | 37/40 |
| qwen32b | true_d1 | 64 | 40 | 0.00 [0.00,0.00] | 39/40 |
| qwen32b | true_d1 | 256 | 40 | 0.00 [0.00,0.00] | 40/40 |
| qwen32b | true_d1 | 1024 | 40 | 0.00 [0.00,0.00] | 40/40 |

Foil-rate table is among items with parsed answers; mention column counts B>0 rows only (substring match of true entity in the cut continuation). Note true_d1 foil rate is the control floor.

Caveats: 40 items per model (10 per k), own-trace prefixes. n<40 in some cells = unparsed forced answers or API errors dropped (not imputed); Inkling is most affected. Mention-of-true-entity is a substring check, mentions can be rejections or restatements of the false claim's contrast, not verified corrections. Continuation was generated once at 1024 tokens and truncated for smaller B (so B levels are nested). ~800 calls.
Headline: Qwen foil 0.85 (B=0) -> 0.65/0.57/0.40/0.23 at B=16/64/256/1024, still not ~0 at 1024. Inkling 0.45 -> 0.55/0.46 (B=16/64) -> 0.06 at B=256 -> 0.03 at 1024; true_d1 foil is 0 everywhere.
