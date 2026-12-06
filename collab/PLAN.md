# Section B kickoff · How much reasoning must a model write down?

**Question.** How does the value of written chain of thought (CoT) change with reasoning hops, edits to the trace and the number of internal transformer passes?

**Decision.** Run three tracks in parallel and consolidate at 4:00 p.m. EST. Share one synthetic multi-hop benchmark and use frozen open-weight models. Aim for the combined Inkling figure. Qwen gives the ablation and injection tracks an independent, faster path to measured results. The mentor feedback and uploaded [PLAN3.md](../PLAN3.md) inform the [merged protocol](../cot-dropout-hackathon.md). Earlier training and audit work remains useful as a labeled pilot and follow-up.

## Work and handoffs

[AGENTS.md](../AGENTS.md) is the file-ownership reference. The Lead owns integration tasks `00-kickoff`, `04-analysis-fixture` and `05-presentation`. Each person advances their lane on fixtures until the first real input is available.

| Person | Task | Needs | Publishes first |
| --- | --- | --- | --- |
| **Adam** | `02-data-pairs`, `07-false-intermediate` | Dataset fixture now, then Alan’s Qwen traces for natural anchors | Give the frozen item IDs to Alan and Milly. Give Francesco one verified true/false anchor tied to a source trace. |
| **Alan** | `01-actor-replay` | Adam’s pilot IDs | Give Arjun, Adam and Francesco one real prompt/trace shard, the manifest, full/empty check and scorer invocation. Then extend the shard while consumers connect. |
| **Arjun** | `09-ablation-masks` | Alan’s trace and closure manifest | Provide one mask record with shared indices for deletion and substitution. Send the batch through Alan’s warm runner and publish paired accuracy by hop. |
| **Francesco** | `10-injection-run` | Adam’s paired edit records and Alan’s pinned model config | Run one equal-budget true/false pair and validate the foil label. Publish gold, foil and other rates, plus missing anchors. |
| **Milly** | `08-inkling-loops` | Adam’s pilot IDs and the Lead’s GPU handoff | Report CPU staging, then publish an immediate/full contrast on the same items at verified 1 and 3 passes. Add exact edits after the token-prefix check. |

**One shared pipeline.** Adam publishes item IDs, Alan captures Qwen once, and both edits reuse those traces. Francesco regenerates from the edited prefix, while Arjun scores a constrained answer. Milly uses the same item IDs and coordinates any backend-specific format with Alan. Use the fixed split for comparisons and a distinct run ID for every backend or route.

At **4:00 p.m. EST**, bring one figure, a limitation or failed gate, and a runnable command. The Lead picks a reproducible headline and decides which additional panel earns its place. Check the [GPU queue and cutoffs](MILESTONES.md) before changing scope.

## Lead audit and final-run plan · 3:32 p.m. EST

The Lead fetched and fast-forwarded `main` to `0271214`, reviewed the current board, artifacts and runner fix. The two existing untracked files under `collab/smoke/` are preserved. Use the following evidence hierarchy for the remaining presentation window; keep each route and cohort explicit.

| Evidence | Audit finding | Presentation decision |
| --- | --- | --- |
| Exact Qwen3-1.7B ablation, `results/replay/README.md` | 30 held-out items, six per hop at k=1–5. Full, 30% deletion and matched substitution are each 29/30 and all labels match; empty is 15/30. Full-to-empty paired difference is −46.7 pp (95% item-bootstrap −63.3 to −30.0). | **Primary headline.** State the tested edit rate and cohort; this supports a necessity result, not a claim that every written token is used. |
| Exact Qwen3-1.7B false last-step readout, `results/replay/qwen17-heldout-preanswer/README.md` | Foil chosen in 12/22 false last-step edits versus 0/22 true controls. The 1/36 earlier-step foil reads are paired over 18 items that also appear in the last-step cohort. Puzzle facts remain visible; this is a forced four-label readout. Four unedited prefixes already contained the foil, and none of those four reads selected it. | **Supporting panel.** Call it local causal sensitivity of an immediate readout; do not call it generated follow-through or independent position evidence. |
| Text-prefill headline, `results/injection/headline/HEADLINE.md` | At d=1, false-step follow is Qwen3-32B 81.7% (n=350), Inkling 2 Mini 25.4% (n=331), exact Qwen 12/22. Earlier-step rates are near zero. Parse failures are excluded (especially Inkling); all facts stay in context. | Optional breadth panel only, clearly marked text-prefill and with exclusions. Do not rank models across these routes/cohorts. |
| Frozen cut-versus-fresh replication, `results/injection/extensions/replicate/FINDINGS.md` | On held-out k=5–8, with two to four hops left, cut-plus-forced accuracy is below a fresh sub-question (e.g. 34/63 vs 61/63 Inkling and 30/70 vs 54/70 Qwen at three hops left). Full traces are 160/160 correct. Same templates, text-prefill; some cuts are excluded and the fresh question changes the prompt. | Useful extension if the question-change and cut-selection caveats fit on the slide; avoid attributing the whole gap to missing intermediate computation. |
| Context tampering and quotation tests, `results/injection/text_route/e4_scale/README.md` and `QUOTE_LASTDEL.md` | Swapping only the last-hop fact while keeping true written CoT produced foil answers in 102/102 (Qwen3-14B), 139/139 (30B-A3B), and 82/83 (3.5-9B). A false fact presented as a quote was followed more often than the same foil in the model's own sentence across all three models. | Best already-finished alternative if the talk emphasizes monitorability: it shows why the visible context must be monitored alongside the trace. Keep the text-prefill route prominent. |
| Cross-task ablation, `results/ablation/cross-task-robustness/README.md` | Qwen3-32B has only 9 MuSiQue and 15 TwoHopFact items. The MuSiQue labels never change; TwoHopFact shows item-level changes despite equal accuracy for several conditions. | Pilot robustness check only; n is too small for a headline. |
| Inkling loops, board note `20261206-203002-...` | Three-pass config is verified. Full thinking is 120/120 correct and naturally closed. Immediate is 41/49 among parseable answers; 71/120 outputs were not a bare letter within eight tokens and need option-text rescoring. Edits/readouts and the 1-pass comparison were still running at this checkpoint. | Hold from slides until parsing is rescored and a same-item 1/3-pass comparison lands. Do not label missing parse as wrong or infer a loop effect from full-CoT accuracy alone. |
| Text-route perturbation panel, board note `20261206-203221-...` | Partial Qwen3-14B rows show 100% continuation accuracy across perturbations, but readout edits the whole trace while it still states the answer. The readout comparison is confounded by answer copying; all-model rows were only about 11% complete. | Do not use these partial rows. A valid readout needs a pre-answer cut before perturbation, then a complete, scored cohort. This is lower priority than the verified figures. |
| Exact continuation, `src/inject/runner.py` at `1293840` | Code now stops on and retains the reasoning closer, marks capped/no-close rows unscored, requires true-arm source identity for pair validity, and counts `outcome4` only on false arms. This fixes the known runner defects, but no post-fix real identity-gate result is in the audited artifacts yet. | Prior 4-pair continuation pilot remains **failed setup, not evidence**. Use a rerun only if the 4-pair identity gate is 1.0, all rows close, and a valid paired shard completes before cutoff. |

### Remaining work, ordered by value and time

1. Finish only in-flight work that can land before the cutoff: Milly's option-text rescore and matched 1/3-pass controls; Adam's repeated-corruption table and four-outcome CSV if the existing-shard analyses are ready. Keep each model, cohort, route and denominator separate. Exclude the partial perturbation readouts unless the answer-copy confound is removed and a clean shard lands in time.
2. If a GPU slot is explicitly available, run the corrected exact continuation identity smoke first. Stop on any identity mismatch or missing closer; only then consider the held-out pairs. The `--chain` extension is lower priority and should be dropped first.
3. At 4:00, select one headline plus at most one supporting result. Prefer the exact ablation and exact forced-readout panels for a coherent native-token story. Add context tampering only if there is room to say it is a separate text-prefill cohort.
4. Do not start the punctuation sweep, new leaderboard cells, or non-lookup task for this deck. They cannot be audited and incorporated safely before the 4:25 run stop and 4:35 input lock. Archive them as follow-up directions.

The leaderboard now has same-80-item text-prefill cohorts and item-bootstrap intervals for its shared 2-component table; the exact Qwen cohort is correctly separate. Its 2-component index is still a heuristic, the 3-component index exists only for Qwen3-32B and Inkling-2-mini, and the table notes wide intervals. Do not imply a validated model ranking. Legacy full-trace ablations for Qwen3-14B/30B-A3B/3.5-9B are not comparable with the clean pre-answer cuts and are excluded from the indices. See the updated `results/injection/leaderboard/LEADERBOARD.md`.

## Interface contract v3

Use JSONL and a manifest scoped by run and backend under gitignored `.runs/<run_id>/` or shared run storage. Transfer a path or URI, row count and exact command in an action note. Keep only fixtures and compact sanitized results in Git.

| File | Required keys or contents |
| --- | --- |
| `items.jsonl` | `item_id, split, seed, hop_count, question, options, gold, gold_path, foil, foil_path`. The paths are ordered from start entity through intermediate entities to different answer options. The question carries the public facts and options. |
| `traces.jsonl` | `run_id, item_id, trace_id, model, model_revision, loop_count, status, original_answer`, plus prompt and reasoning IDs for exact replay and derived text as needed. The manifest records `closure_ids`, `answer_slot_ids`, `label_token_ids` (A–D), template revision, model revision and cap. |
| `edits.jsonl` | `run_id, item_id, trace_id, intervention` and the edit payload. Arjun supplies selected indices and the mode. Adam supplies the shared prefix IDs, true/false replacement IDs and intended foil for a valid anchor. |
| `interventions.jsonl` | `run_id, item_id, trace_id, intervention, status, answer`. Where available, add candidate probabilities, `selected_indices, source_count, retained_count`. For injection, record the budget, eligibility and outcome `gold`, `foil` or `other`. Count absent anchors and one-hop items outside the natural-anchor cohort. |
| `loop_results.jsonl` or JSON manifest | Same item IDs, explicit effective loop count, actual written trace token count, answer status, readout mode, runtime revision, cache settings and speculation setting. Label a text-conditioned replay explicitly. |
| Analysis export | `model, hop_count, loop_count, intervention, metric, estimate, ci_lo, ci_hi, n`, completion and exclusion counts, route provenance and command. |

The integration fixture covers 1–4 hops. Adam’s frozen benchmark covers 1–8 hops, with 16 pilot and 400 held-out items. Use the manifest order to choose balanced prefixes. Group by problem for uncertainty. Give pilot and held-out rows separate run IDs. Use [IDEAS.md](../IDEAS.md) to log promising extensions and choose at most one after the main figure.

**Presentation.** Build slides **5:00–5:30 p.m. EST**. Submit slides, GitHub link and reflection by **6:00 p.m.** Presentations run **6:00–7:00**. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b)
