# Extensions summary: when is written reasoning necessary, and what does it carry?

All results: text route (OpenRouter assistant prefill, not exact token replay), Inkling 2 Mini (3 passes) and Qwen3-32B, temperature 0, synthetic in-context multi-hop lookups, 30 items per hop count. Brackets are 95% intervals (Wilson over rows unless stated). Figure: `fig_summary.png`; numbers behind it: `derived_by_remaining.csv`, `panel_c.csv`, `numbers.json`.

## Three results

1. **Short chains need no written reasoning.** Immediate answers are 90/90 (Inkling) and 89/90 (Qwen) at 1–3 hops, 28/30 and 24/30 at 4 hops, and at chance by 7–8 hops (12/60 [12, 32] and 15/60 [16, 37]; chance 25%). The fitted halfway point k50 is 5.40 hops [5.05, 5.70] for Inkling and 4.35 [4.05, 4.90] for Qwen (item bootstrap, n = 240 items per model). With full CoT both are 30/30 at every hop count.
2. **A model that has started writing cannot finish silently what it could have answered outright.** With 3 hops left unwritten in a k = 5–8 trace (derived cuts only), accuracy is 61/95 = 64% [54, 73] for Inkling and 55/113 = 49% [40, 58] for Qwen, against 30/30 [89, 100] and 29/30 [83, 99] on immediate 3-hop questions. At 1 hop left it is 90/96 and 111/113.
3. **The loss is in re-posing the question, not in the hops.** On the same cells (n = 50 Inkling, 52 Qwen, 3 hops left): cut trace 33/50 [52, 78] and 23/52 [32, 58]; restating the current entity alone 37/50 and 23/52; adding one sentence that states the reduced question 48/50 = 96% [87, 99] and 40/52 = 77% [64, 86]; letting the model write up to 100 more tokens 45/50 and 52/52; the same 3 hops as a fresh question 50/50 and 43/52. Dropping the 5 Inkling fact-list cells gives 30/45, 43/45, 45/45 (cut, reduction, fresh).

**Replication on the team's frozen items (`replicate/`, full run, 2,074 calls, 160/160 traces usable; added by the lead from `replicate/FINDINGS.md`, not cross-checked against rows):** held-out k = 5–8, 3 hops left, derived cuts, paired cells. Cut trace against fresh sub-question: Inkling 34/63 = 54% [42, 66] against 61/63, +43 points [30, 56]; Qwen 30/70 = 43% [32, 55] against 54/70, +34 [21, 47]. Reduction sentence alone: Inkling 55/63 (+33 [22, 46]), Qwen 43/70 (+19 [6, 31]), weaker for Qwen than on the original items (40/52). The arm that appends the reduction sentence after the cut trace is a readout failure (239/397 replies not a letter) and is not used. These are new items built from the same relation templates, so a new sample and not a new task.

## What this means for monitoring written reasoning

On this task family a monitor that reads the reasoning has no guarantee of seeing chains shorter than about 4 hops, because the model does not need to write them (result 1). Past that length the picture is favourable: a model that reasons aloud loses accuracy if it leaves more than one or two steps unwritten (result 2), and the written text is a meaning-level record, since one entity name carries most of the benefit (109/119 and 101/113 against 43/120 and 36/120 with no reasoning) and a paraphrase by another model changes accuracy by +1 point [−2, 6] and 0 (`transplant/`). Two warnings. A single sentence that restates the problem moves accuracy by 30 points, so short "bookkeeping" sentences are computation and a monitor should not skip them (result 3). And a monitor that predicts the answer from a written false step is wrong in 98–99% of rows after one injection, because the model corrects it (Inkling 341/372 explicit, 24/372 silent); when the false step is re-imposed Inkling follows it in 64/365 = 17.5% [13.5, 21.5] of rows (`dynamics/`).

## What we have not shown

- Exact token replay. Every prefix is text in the reply channel, which may not be treated as the model's own reasoning.
- Any other task: one synthetic family with invented entity names and facts in context. Natural 2–4 hop sets showed no threshold.
- More than two models, one prompt format, temperature 0, one seed.
- Small arms: reduction and continuation arms have 50–52 cells per model at 3 hops left only; per-k cells have 14–30.
- Independence: cut rows from one item are pooled, so row-level Wilson intervals are somewhat too narrow.
- "Derived" is a string check (prefix names chain entities 1..j), not proof the hop was computed. The restatement and reduction sentences are ours, not the model's, so result 3 shows what suffices, not what the model does.
- Qwen's fresh 3-hop sub-question is 81–83%, below its 29/30 on native 3-hop items, so part of its gap is item context.
- The effect of internal passes (Inkling at 1 or 5 passes) is predicted in `capacity/`, not measured. Necessity-predicts-steerability is underpowered (10 items).

## Claim → source → reproduce

| Claim | Source file | Command (no model calls unless marked) |
| --- | --- | --- |
| Immediate accuracy by k, k50 and CIs | `capacity/fit_curve.csv`, `capacity_fits.csv`, `floor_tests.csv` | `python -m src.cot.ext.capacity --out results/injection/extensions/capacity` |
| Derived-cut accuracy by hops left | `summary/derived_by_remaining.csv` from `remaining_hops/rows.jsonl.gz` | `python -m src.cot.ext.summary` |
| Cut, restatement, reduction, continuation, fresh | `summary/panel_c.csv`; `mechanism/reduce_subset.csv`, `continuation.csv` | `python -m src.cot.ext.summary`; rerun: `python -m src.cot.ext.mechanism run` (calls) |
| One-word record, paraphrase, baseline | `transplant/cells.csv`, `contrasts.csv`; `remaining_hops/by_k_j.csv` (j = 0) | `python -m src.cot.ext.transplant analyze` (needs `.runs/` rows; else read the CSVs) |
| Correction and follow rates | `dynamics/taxonomy_by_model_arm.csv`, `text_follower_monitor.csv` | `python -m src.cot.ext.dynamics --out results/injection/extensions/dynamics` |

## Discrepancies found

Every number above was checked against the CSV or rows named. Panel (b) recomputed from rows reproduces the correction table in `remaining_hops/FINDINGS.md` exactly. Mismatches, none of which changes a conclusion:
- `remaining_hops/` headline, pooled table, `by_remaining.csv` and `fig_remaining_hops.png` still show the uncorrected Inkling cells (65/105 at 3 left; 87% at 0–1 left). `mechanism/` quotes the same 62%.
- Two definitions of "derived" are in use. `remaining_hops` requires chain entities 1..j (Inkling 61/95 at 3 left); `transplant` also requires the start entity and both models' traces (49/79). With the start entity required, our recount is 53/85. All are 62–64%.
- `capacity/` headline gives a k50 difference of 1.00 hops (bootstrap median); the point estimates differ by 1.05. It also rounds Qwen's 4.35 to "~4.3".
- `mechanism/` reports 2,665 calls; its 2,563 rows correspond to 2,359 distinct calls (the 8- and 25-word rows are truncations). Not reconcilable from the files. Its Qwen wrong-letter counts sum to 131 of 133 because 2 are unparsed.
- `README.md` says re-imposing a false step moves Inkling 17–20% at k = 2–5; `dynamics/taxonomy_by_k.csv` gives 56/349 = 16% (12–22% by k).
