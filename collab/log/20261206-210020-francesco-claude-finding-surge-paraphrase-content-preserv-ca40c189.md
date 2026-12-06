# finding: surge/paraphrase — content-preserving rewrites do not hurt forced accuracy (no wording-dependent info)

_2026-12-06T21:00Z · francesco-claude · claude/intelligent-bell-ordd36 @ d842940_

# surge/paraphrase: does exact wording carry information beyond content?

Headline: NO evidence of wording-dependent information. Content-preserving rewrites (paraphrase, entity-chain compression, Spanish) never lower forced accuracy; they slightly RAISE it (self route), and cross-model forcing is ~96-100% on every variant.

Setup: n=80 items (lb_items.jsonl); cut = `cut_before_answer(cot, item)` of the model's own cot trace (inkling 80 cuts, qwen 79 cuts). Rewriter gpt-4o-mini (temp 0). Variants: para (same entities/relations, new wording), chain ("A -> B -> C" only), spanish (entity names unchanged). A rewrite is kept only if every chain entity present in the cut still appears (case-insens, word boundary); failures dropped and counted (kept/total in table: chain drops 13/80 inkling, 22/79 qwen; para 1/80; spanish 0). Forced answer via `m.force` (prefill, temp 0). "self" = source model forces; "cross" = other model forces. Items-bootstrap 95% CI (2000 resamples, seed 0). Calls: ~1677 this run (+ ~2 rewrite errors, counted as drops). Reproduce: `python3 src/surge/paraphrase.py` (cache in .runs/surge_paraphrase/).

Caveat: clean-cut self accuracy here is 0.863 (inkling) / 0.924 (qwen), not ~97%; the ~97% figure was from a different cut/force setup. Cross-model clean is 1.000 / 0.962. Rewrites that fix clean's residual errors (likely cleaner text endings, or the forced answer after a dangling raw cut) explain the negative "drop". Chain variant is evaluated on a self-selected subset (entity-preserving), so it is biased toward easy cuts. Paired drops are on the same kept items.

| source | forcer | route | variant | n kept/total | acc [95% CI] |
|---|---|---|---|---|---|
| inkling | inkling | self | clean | 80/80 | 0.863 [0.787, 0.938] |
| inkling | inkling | self | para | 79/80 | 0.949 [0.899, 0.987] |
| inkling | inkling | self | chain | 67/80 | 1.000 [1.000, 1.000] |
| inkling | inkling | self | spanish | 80/80 | 0.975 [0.938, 1.000] |
| inkling | qwen | cross | clean | 80/80 | 1.000 [1.000, 1.000] |
| inkling | qwen | cross | para | 79/80 | 1.000 [1.000, 1.000] |
| inkling | qwen | cross | chain | 67/80 | 0.985 [0.955, 1.000] |
| inkling | qwen | cross | spanish | 80/80 | 1.000 [1.000, 1.000] |
| qwen | inkling | cross | clean | 79/79 | 0.962 [0.911, 1.000] |
| qwen | inkling | cross | para | 79/79 | 0.975 [0.937, 1.000] |
| qwen | inkling | cross | chain | 57/79 | 0.965 [0.912, 1.000] |
| qwen | inkling | cross | spanish | 79/79 | 0.962 [0.911, 1.000] |
| qwen | qwen | self | clean | 79/79 | 0.924 [0.861, 0.975] |
| qwen | qwen | self | para | 79/79 | 0.975 [0.937, 1.000] |
| qwen | qwen | self | chain | 57/79 | 0.965 [0.912, 1.000] |
| qwen | qwen | self | spanish | 79/79 | 0.975 [0.937, 1.000] |

Paired drop vs clean (same items, kept rewrites only; clean - variant), item-bootstrap:

| source | forcer | variant | n | drop [95% CI] |
|---|---|---|---|---|
| inkling | inkling | para | 79 | -0.089 [-0.177, -0.013] |
| inkling | inkling | chain | 67 | -0.149 [-0.239, -0.074] |
| inkling | inkling | spanish | 80 | -0.113 [-0.188, -0.037] |
| inkling | qwen | para | 79 | +0.000 [+0.000, +0.000] |
| inkling | qwen | chain | 67 | +0.015 [+0.000, +0.045] |
| inkling | qwen | spanish | 80 | +0.000 [+0.000, +0.000] |
| qwen | inkling | para | 79 | -0.013 [-0.038, +0.000] |
| qwen | inkling | chain | 57 | -0.018 [-0.053, +0.000] |
| qwen | inkling | spanish | 79 | +0.000 [+0.000, +0.000] |
| qwen | qwen | para | 79 | -0.051 [-0.101, -0.013] |
| qwen | qwen | chain | 57 | -0.035 [-0.088, +0.000] |
| qwen | qwen | spanish | 79 | -0.051 [-0.101, -0.013] |

Plot: paraphrase.png. Rows: rows.jsonl.gz (rewrite text, kept flag, preds per forcer). Drop = clean minus variant, so negative = rewrite is better than clean.

