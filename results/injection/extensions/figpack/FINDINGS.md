# figpack: deck-ready figures (16:9, 150 dpi) recomputed from committed CSVs/rows (no model calls)

**Headline: across four models, reasoning that is cut with 3 hops left loses 27-43 points against a fresh 3-hop question (Q2); no-reasoning accuracy collapses at about 4 hops for lookup but by 2-3 steps for arithmetic and state tracking (Q1); and false steps written into the reasoning steer the answer 2-6% (one step) to 19% / 3% (re-imposed, Inkling / Qwen3-32B) and 26-35% (two consistent steps) (Q3).**

Route: text prefill (OpenRouter), temperature 0, NOT exact replay. Palette: Inkling orange, Qwen3-32B blue, Qwen3-14B green, Qwen3.5-9B pink, in every figure. Intervals: Wilson 95% on rows (rows share items, so they are somewhat narrow; item-clustered intervals are in each source FINDINGS). Every plotted value is in `numbers.csv` with counts, n and source file. Cohorts are never pooled.

| figure | file | what it shows | CoT condition | bears on |
|---|---|---|---|---|
| F1 | fig1_cut_vs_fresh.png | 3 hops left: cut / fresh / full reasoning / no reasoning, 4 models | cut, fresh, full, none | Q2 |
| F2 | fig2_hops_needed.png | no-reasoning accuracy vs steps; lookup, arithmetic, state tracking (dotted: full reasoning) | none vs full | Q1 |
| F3 | fig3_false_statements.png | share ending on the false answer: one false step, re-imposed, two consistent | edited reasoning, model continues | Q3 |
| F4 | fig4_summary.png | 2x2 of F1-F3 plus fact-check monitor recall / false alarms | all | Q1-Q3 |

## F1 (3 hops left; counts correct/n)
| model | cut + forced | fresh 3-hop | full reasoning | no reasoning |
|---|---|---|---|---|
| Inkling | 34/63 | 61/63 | 80/80 | 34/80 |
| Qwen3-32B | 30/70 | 54/70 | 80/80 | 23/80 |
| Qwen3-14B | 28/60 | 45/60 | 60/60 | 21/60 |
| Qwen3.5-9B | 19/60 | 35/60 | 60/60 | 15/60 |
Sources: replicate/ (Inkling, Qwen3-32B, 20 items per k) and thirdmodel/ (15 per k) rows and traces; held-out k=5-8; fresh restricted to the items that have a cut. Full reasoning = uncapped correct traces. No reasoning = full question answered immediately (pooled k=5-8). Reading: the answer depends on the whole written chain; a half-written one does not carry it. For a monitor: reasoning text that stops early does not guarantee the answer follows from it.

## F2
Lookup: capacity/accuracy_by_k.csv (shared k=1-5 plus hard k=6-8, n=30 per point). Arithmetic: nonlookup/necessity_by_k.csv, state tracking: statetrack/necessity_by_k.csv (n=20 per point, k=2-8). Only Inkling and Qwen3-32B have per-k curves. Pooled k=4-8 no-reasoning: lookup 51%/41%, arithmetic 30%/37%, state 25%/26% (Inkling/Qwen, see numbers.csv); chance 25%. Full reasoning is 95-100% everywhere. Reading: where immediate answers fail, the written steps are doing the work, and they do it earlier on non-lookup tasks.

## F3
Left (current shards, regen=continue, eligible, status ok): single false step followed 65/1109 Inkling, 20/1120 Qwen3-32B; re-imposed 206/1105, 36/1110. Right (coherentchain/rows.jsonl.gz, k=5-8): control 0/80, 0/103; single 0/80, 6/103; two consistent false steps 21/80 Inkling, 36/103 Qwen3-32B. Reading: a false step is mostly repaired, but a self-consistent false chain steers a quarter to a third of answers, and a reader of the text can see it (Fig 4D: fact-check recall 323/323 Inkling, 41/41 Qwen, false alarms 85/2310, 34/1790; quotecheck/row_flags.csv).

## Missing (not plotted; no source)
Qwen3-14B and Qwen3.5-9B: per-k no-reasoning curves, false-step rates, monitor recall (see missing.csv). No chance line on F3 (not applicable).

## Caveats
- The Qwen3-32B false-step counts (20/1120, 36/1110) are larger than the brief's (15/888, 23/877) because the shards have grown since; the Inkling counts match. Coherentchain was partial when rendered: rerun the command after it is final.
- Cut vs fresh arms are not matched in difficulty; fresh is a shorter problem.
- Lookup k=1-5 and k=6-8 come from different item sets; Wilson on rows, not items.

Reproduce: `python -m src.cot.ext.figpack` (writes figures, numbers.csv, missing.csv).
