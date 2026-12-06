# Replication on the frozen benchmark (`data/items.jsonl`, held-out k=5-8)

**Both contrasts replicate in direction on the team's frozen items: a correct CoT cut with 3 hops left is answered
at 54% (Inkling 2 Mini, 34/63) and 43% (Qwen3-32B, 30/70), while a fresh 3-hop sub-question from the same entity
gets 97% (61/63) and 77% (54/70). One reduction sentence recovers most of the gap for Inkling (87%, 55/63) and
about half of it for Qwen (61%, 43/70), which is weaker than the original 96% / 77%.**

Setup: first 20 held-out items per k by `order` (80 items), text route (OpenRouter prefill, not exact replay), temperature 0, Inkling 2 Mini @PrimeIntellect and Qwen3-32B @DeepInfra. Full-CoT traces (12,000-token cap):
160/160 correct, 0 capped, 0 excluded. 2,074 calls. Cells are paired: the same item and cut position in every arm.
Only derived cuts are used (prefix names every chain entity 1..j and none after j). Wilson 95% intervals after
percentages; differences use an item-clustered bootstrap (5,000 draws).

| model | hops left | cut + forced | fresh sub-q, immediate | reduction sentence only | fresh - cut [95% CI] | reduce - cut [95% CI] |
|---|---|---|---|---|---|---|
| Inkling | 2 | 52/59 (88%; 77-94) | 59/59 (100%; 94-100) | 57/59 (97%; 88-99) | +12pp [+5, +20] | +8pp [+2, +17] |
| Inkling | 3 | 34/63 (54%; 42-66) | 61/63 (97%; 89-99) | 55/63 (87%; 77-93) | +43pp [+30, +56] | +33pp [+22, +46] |
| Inkling | 4 | 26/65 (40%; 29-52) | 53/65 (82%; 70-89) | 39/65 (60%; 48-71) | +42pp [+29, +54] | +20pp [+9, +31] |
| Qwen | 2 | 50/70 (71%; 60-81) | 66/70 (94%; 86-98) | 69/70 (99%; 92-100) | +23pp [+11, +34] | +27pp [+17, +39] |
| Qwen | 3 | 30/70 (43%; 32-55) | 54/70 (77%; 66-85) | 43/70 (61%; 50-72) | +34pp [+21, +47] | +19pp [+6, +31] |
| Qwen | 4 | 20/70 (29%; 19-40) | 32/70 (46%; 35-57) | 27/70 (39%; 28-50) | +17pp [+6, +30] | +10pp [+0, +21] |

| model | hops left | arm | original (synthetic fixtures) | replication (frozen benchmark) |
|---|---|---|---|---|
| Inkling | 3 | cut | 65/105 (62%) | 34/63 (54%) |
| Inkling | 3 | fresh | 105/105 (100%) | 61/63 (97%) |
| Inkling | 3 | reduction | 48/50 (96%) | 55/63 (87%) |
| Inkling | 4 | cut / fresh | 43/100 (43%) / 90/100 (90%) | 26/65 (40%) / 53/65 (82%) |
| Qwen | 3 | cut | 55/113 (49%) | 30/70 (43%) |
| Qwen | 3 | fresh | 91/113 (81%) | 54/70 (77%) |
| Qwen | 3 | reduction | 40/52 (77%) | 43/70 (61%) |
| Qwen | 4 | cut / fresh | 38/113 (34%) / 57/113 (50%) | 20/70 (29%) / 32/70 (46%) |

Immediate, full question, k=5/6/7/8 (n=20 each): Inkling 20, 5, 4, 5; Qwen 8, 4, 3, 8 correct. Fresh sub-question on
all 80 items at 2/3/4 hops: Inkling 79, 78, 67; Qwen 76, 62, 36 of 80.

## Caveats
- The reduction arm follows the original design: the prefix is only the sentence "So far: ... is X. So the question
  reduces to: ...", with no trace text. The arm that appends that sentence to the cut trace failed as a readout:
  239/397 forced replies were not a letter (the model wrote a description after "Answer:"), giving 18/63 and 9/70 at
  3 hops left when unparsed counts as wrong. Among parsed replies: Inkling 18/31, Qwen 9/9. Not interpretable.
- Reduction is below fresh at 3 hops left (Inkling 87% vs 97%, Qwen 61% vs 77%), so the sentence does not fully
  substitute for being asked the sub-question. The original showed no such gap (n=50, 52).
- Dropped cells of 240 per model: Inkling 39 with no clean cut and 14 fact-list (not derived) cuts; Qwen 30 with no
  clean cut. Original cut numbers were not filtered for derived cuts, so the Inkling comparison is approximate.
- Same relation templates as the synthetic fixtures: new items, not a new task. One run at temperature 0, one
  provider per model. Unparsed forced answers count as wrong (3 in the cut arm).
- Inference, not shown here: the deficit comes from the question the model is answering, not the missing hops.
- Reproduce: `python -m src.cot.ext.replicate run && python -m src.cot.ext.replicate analyze` (needs OpenRouter key).
Files: `by_condition.csv` (with `orig_*`), `immediate_by_k.csv`, `traces_summary.csv`, `tables.md`, `fig_replicate.png`,
`rows.jsonl.gz` (1,914 rows), `traces.jsonl.gz` (160). Code: `src/cot/ext/replicate.py`.
