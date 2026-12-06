# Section B kickoff · How much reasoning must a model write down?

**Question.** How does the value of written chain of thought (CoT) change with reasoning hops, edits to the trace and the number of internal transformer passes?

**Decision.** Run three tracks in parallel and consolidate at 4:00 p.m. EST. Share one synthetic multi-hop benchmark and use frozen open-weight models. Aim for the combined Inkling figure. Qwen gives the ablation and injection tracks an independent, faster path to measured results. The mentor feedback and uploaded [PLAN3.md](../PLAN3.md) inform the [merged protocol](../cot-dropout-hackathon.md). Earlier training and audit work remains useful as a labeled pilot and follow-up.

For the current cross-lane evidence map and unresolved audits, see the [research guide](../RESEARCH_GUIDE.md).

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

## Lead audit and final-run plan · 3:39 p.m. EST

The Lead fetched and merged current `origin/main` (`a6120cd`), reviewed the latest board, artifacts and runner fix. The two existing untracked files under `collab/smoke/` are preserved. Use the following evidence hierarchy for the remaining presentation window; keep each route and cohort explicit.

| Evidence | Audit finding | Presentation decision |
| --- | --- | --- |
| Exact Qwen3-1.7B ablation, `results/replay/README.md` | 30 held-out items, six per hop at k=1–5. Full, 30% deletion and matched substitution are each 29/30 and all labels match; empty is 15/30. Full-to-empty paired difference is −46.7 pp (95% item-bootstrap −63.3 to −30.0). | **Primary headline.** State the tested edit rate and cohort; this supports a necessity result, not a claim that every written token is used. |
| Exact Qwen3-1.7B false last-step readout, `results/replay/qwen17-heldout-preanswer/README.md` | Foil chosen in 12/22 false last-step edits versus 0/22 true controls. The 1/36 earlier-step foil reads are paired over 18 items that also appear in the last-step cohort. Puzzle facts remain visible; this is a forced four-label readout. Four unedited prefixes already contained the foil, and none of those four reads selected it. | **Supporting panel.** Call it local causal sensitivity of an immediate readout; do not call it generated follow-through or independent position evidence. |
| Text-prefill headline, `results/injection/headline/HEADLINE.md` | At d=1, false-step follow is Qwen3-32B 81.7% (n=350), Inkling 2 Mini 25.4% (n=331), exact Qwen 12/22. Earlier-step rates are near zero. Parse failures are excluded (especially Inkling); all facts stay in context. | Optional breadth panel only, clearly marked text-prefill and with exclusions. Do not rank models across these routes/cohorts. |
| Frozen cut-versus-fresh replication, `results/injection/extensions/replicate/FINDINGS.md` | On held-out k=5–8, with two to four hops left, cut-plus-forced accuracy is below a fresh sub-question (e.g. 34/63 vs 61/63 Inkling and 30/70 vs 54/70 Qwen at three hops left). Full traces are 160/160 correct. Same templates, text-prefill; some cuts are excluded and the fresh question changes the prompt. | Useful extension if the question-change and cut-selection caveats fit on the slide; avoid attributing the whole gap to missing intermediate computation. |
| Context tampering and quotation tests, `results/injection/text_route/e4_scale/README.md` and `QUOTE_LASTDEL.md` | Qwen3-14B context swap reproduces: clean continuation 102/102 foil vs 0/102 no-swap; forced readout 80/102 foil with 21 parse failures and 1 other vs 0/102 foil control. Qwen3-30B-A3B counts conflict across CTX_SWAP_raw, README/findings and row-level reconstruction; exclude pending reconciliation. Qwen3.5-9B clean continuation is 82/83. | Optional monitorability panel: use Qwen3-14B only and label text-prefill. Do not use the mixed-model figure until 30B is resolved. |
| Inkling loop controls and native readouts, `origin/milly/loops` (through `b879a1c`) | Same 120 native exact-token held-out items: full CoT 118/120 at 1 pass and 120/120 at 3. On k=5–8 continue-after-entity-mask (n=80), 49/80 at 1 pass vs 80/80 at 3; all 31 one-pass misses hit the 4096-token cap, with no wrong answers. In a clean pre-answer cut, a 3-pass reader gets 57/80 from the same text vs 31/80 for a 1-pass reader; 3-pass identity readout is 57/80, punctuation/layout arms 55–58/80, matched punctuation deletion 53/80. | Strong alternate support panel. One pass is off-distribution; label cap outcomes and avoid generalizing from one task. 1/3/5-pass ablation square remains in flight. |
| Clean pre-answer text perturbations, `results/injection/perturb_text/readout_pre/SUMMARY.md` | Answer-copy confound is removed by cutting before the first final claim. The 80-item text-prefill batch shows near-identity scores for punctuation/format arms among parsed rows, but parse failures vary substantially (e.g. Inkling 28/80 on `no_punct`, 61/80 on `mask_entities`; Qwen 77/79 on `mask_entities`). Entity-only text scores 80/80 Inkling and 77/79 Qwen; reverse-sentence scores 72/80 and 58/79. | Optional exploratory panel only. Exclude `mask_entities` as unscorable and show parse counts beside any other arm; text-prefill results are not exact replay. |
| Repeated corruption, `results/injection/text_route/adam_heldout_h58/SUMMARY.md` | Inkling text-prefill: at 5 hops, a single false step follows foil 2% (200 rows, 50 items) while two-step override follows foil 32% (200/50); at 6 hops, 4% vs 21%. At 7–8 hops override is 25%/21%, with n=45/6 items. | Interesting dose-response candidate from existing data. Use only as a text-route, Inkling-specific extension with hop denominators; k=8 is too small for a headline. |
| Cross-task ablation, `results/ablation/cross-task-robustness/README.md` | The Qwen3-32B new replay covers only 9 MuSiQue and 15 TwoHopFact items. The separate 192-readout non-puzzle pilot has complete outputs but remains a small pilot. | Robustness/follow-up only; do not suggest broad task generality from these samples. |
| Native pre-answer loop readout, board note `20261206-203315-...` | The fixed `runner_forced.py` cuts before answer claims and forces one A–D token; same B200 run is queued after the one-pass engine. Expected near 4:00. The earlier whole-trace readout retained an explicit answer in 108/120 traces and is invalid for that causal question. | Include only if the clean paired 1/3-pass shard arrives with parse/coverage counts before consolidation. |
| Exact continuation, `src/inject/runner.py` at `1293840` | Code now stops on and retains the reasoning closer, marks capped/no-close rows unscored, requires true-arm source identity for pair validity, and counts `outcome4` only on false arms. Alan reports one GPU allocation with Milly's varloop run active, so no post-fix smoke has started. | Prior 4-pair continuation pilot remains **failed setup, not evidence**. Run only the 4-pair identity/closure gate after Milly releases the slot; stop on mismatch or no closer. Drop this panel if no slot by 4:00. |

### Remaining work, ordered by value and time

1. Finish only already-running work before 4:00: Milly's native pre-answer readout, Adam's repeated-corruption/four-outcome summary, and the hosted pre-answer perturbation cleanup. Report closures, parse failures and denominators. The old whole-trace perturbation readouts are excluded.
2. Alan's 3:40 note confirms the Modal allocation allows one GPU and Milly's B200 run is active. Do not overlap jobs. After an explicit release, run only the corrected 4-pair identity/closure smoke; if no slot opens by 4:00, preserve the fix and leave continuation outcomes out. No `--chain` expansion.
3. At 4:00, use exact Qwen ablation as the primary result. Select at most one support: exact false-step readout for a unified Qwen story; native Inkling pass/repair-budget comparison for the internal-passes question if its pre-answer panel clears; or context swap/repeated override for monitorability with a text-prefill label.
4. Do not launch a punctuation sweep or non-lookup run for this deck. The staged cross-task proposal is explicitly post-lock follow-up; no pilot launch is implied. Stop new runs at 4:25 and freeze inputs at 4:35.

The leaderboard now has same-80-item text-prefill cohorts and item-bootstrap intervals for its shared 2-component table; the exact Qwen cohort is correctly separate. Its 2-component index is still a heuristic, the 3-component index exists only for Qwen3-32B and Inkling-2-mini, and the table notes wide intervals. Do not imply a validated model ranking. Legacy full-trace ablations for Qwen3-14B/30B-A3B/3.5-9B are not comparable with the clean pre-answer cuts and are excluded from the indices. See the updated `results/injection/leaderboard/LEADERBOARD.md`.

## 4:00 Lead decision

Use the [selected presentation figures and speaker notes](../writeup/PRESENTATION_CHECKPOINT.md) for the deck. The exact Qwen ablation is the headline. The native Inkling square is the supporting experiment. Exact false-step readout is available for the appendix. The corrected exact continuation rerun has zero valid pairs and stays out. See [current milestones and queue](MILESTONES.md).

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
