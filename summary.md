# Project summary and research audit

**Start here.** This is the human-facing entry point for the project question, evidence, cross-lane connections, and audit holds. The snapshot is from approximately 4:05 p.m. EST on December 6. The team continues to publish; check the [message board](collab/README.md) and source commit for updates.

The three tracks investigate how changes to written reasoning affect a model's answer: remove part of the trace, inject a false intermediate, and vary Inkling's internal passes. On the current lookup tasks the model sees the puzzle facts in the prompt.

## How the projects connect

The shared question is how the information in written reasoning affects a model's answer. Our three interventions ask different parts of it. All use controlled tasks with known answers, and the lookup puzzles show the relevant facts in the question.

1. **Remove or alter the trace.** With Qwen3-1.7B exact replay, 30% deletion and matched substitution preserve the full-trace answer on all 30 items, while an empty trace reduces accuracy from 29/30 to 15/30. Completed traces may already contain answer cues. This is evidence about the tested readout and masks. [Exact replay and reproduction](results/replay/README.md)
2. **Change an intermediate.** On exact Qwen replay, a false last written intermediate yields 12/22 foil choices vs 0/22 true controls. Hosted text-prefill studies extend the intervention across more models and positions, with parsing and cohort differences. The immediate forced answer and continued reasoning are separate outcomes. [Exact false-step audit](results/replay/qwen17-heldout-preanswer/README.md) · [Hosted leak check](results/injection/text_route/e4_scale/HEADLINE_LEAKCHECK.md)
3. **Change the reader's internal passes.** On 80 matched Inkling traces, a forced answer is correct 31/80 at one pass and 57/80 at three passes. At three passes, random deletion of 25% scores 52/80 and removing the last 25% scores 38/80, compared with 57/80 at zero removal. The random arm also loses five net correct answers (−6.25 pp; exploratory 95% item bootstrap −11.25 to −1.25). This combines internal computation and trace location within one model. One pass is outside the post-training setting. [Native square and rows](results/loops/square/README.md) · [Paired figure](writeup/fig_inkling_checkpoint.pdf) · [Prompt-swap audit](writeup/INKLING_PROMPT_SWAP_AUDIT.md)

Together these results support a measured claim: a written trace can carry useful information, its location can matter, and a model can extract different amounts from the same partial trace when its internal computation changes. They motivate checking both a final inference and the context it uses. They do not establish that the trace fully reveals internal reasoning or that the same mechanism applies to every task.

## Extensions and useful contrasts

| Question | Evidence and connection | Read with care |
| --- | --- | --- |
| Does the reader matter, or the trace? | On a shared fact-worded false prefix, Inkling follows the foil 39/40 at a forced readout. This complements the lower pooled rate on its own traces and the within-model pass comparison. [Same-text study](results/corruption/same_text/README.md) | Shared text is constructed from puzzle facts, not a model's own trace. The result does not isolate a single cause for differences across models or runs. |
| What happens if the model can continue? | Single false steps are often repaired; a re-imposed step can increase foil answers. [Repeated corruption](results/corruption/repeated/README.md) · [Continuation statistics](results/injection/extensions/stats/FINDINGS.md) | Distinguish a correct final answer from an explicit correction of the false statement. Rows may share items; each source specifies its aggregation. The exact Qwen continuation pilot failed its identity gate. |
| Can the context redirect a true trace? | Qwen3-14B, hosted text-prefill: clean-prefix continuations select the foil 102/102 after the final fact is swapped vs 0/102 unchanged. [Protocol and rows](results/injection/text_route/e4_scale/README.md) | The prefix is selected and the prompt changes. The forced swap arm has 21 parse failures among 102; 30B context-swap tallies are disputed and held. |
| Does it generalize beyond lookup? | In arithmetic, forced answers follow a falsified final value 139/139 for Inkling and 137/140 for Qwen3-32B. Continuing after a middle error gives gold 99/119 and 107/116 respectively. [Arithmetic study](results/injection/extensions/nonlookup/FINDINGS.md) | Hosted text-prefill, selected traces, one run; the one-step-left control is near chance. A separate staged ablation comparison hits floor on arithmetic, which is a different measurement. |
| Can a reader resume a partial chain? | With three hops left, Inkling's forced cut gives 34/63 vs 61/63 on a fresh sub-question; Qwen3-32B gives 30/70 vs 54/70. [Frozen replication](results/injection/extensions/replicate/FINDINGS.md) | The fresh arm changes the question; only eligible cuts enter the paired comparison. This comparison alone cannot identify the cause of the gap. |

### Exploratory cross-model continuation pilot

On 12 matched lookup puzzles, Qwen3-32B received a partial reasoning trace written by Inkling or Qwen, or no trace. After up to 64 visible continuation tokens and a forced answer, intact Inkling text scored 12/12, intact Qwen text 11/12, and empty text 4/12. At zero continuation tokens the corresponding scores were 8/12, 8/12 and 3/12. Among Inkling-written traces, deleting the last 25% gave 3/12 at zero tokens and 12/12 after 64; random deletion gave 6/11 parsed and 11/12. This is a small selected hosted text-prefill pilot, not a direct comparison of hidden representations. Source lengths differed substantially, 82/84 continuations hit their cap, and the empty continuation request had no assistant-prefill message. [Protocol, complete results and caveats](results/injection/extensions/foreign_budget/README.md)

## Audit holds and corrections for owners

| Issue | Evidence and action |
| --- | --- |
| **30B context swap** | The clean-prefix raw summary, published findings and reconstruction do not yet agree. Use the verified 14B result and keep 30B on hold until the owner identifies the source runs, cut filter and same-row join. The surge audit calls the original raw file stale but could not independently reproduce the clean filter. [Lead note](collab/log/20261206-205105-alan-codex-finding-to-francesco-and-presenter-audit-a4cb2190.md) · [Surge audit](results/injection/surge/audit/RESULT.md) |
| **Same-text vs own-trace locality** | The 8-of-9 result is 85–98% on 40 identical constructed prefixes per model; Llama is 24/40. Earlier-step rates come from separate own-trace cohorts. Exact Qwen earlier-step foil is 1/36 (2.8%), not ≤2%. Label datasets and routes rather than combine these into one experiment. [Same-text results](results/corruption/same_text/README.md) · [Exact readout](results/replay/qwen17-heldout-preanswer/README.md) |
| **Recovery and silent corrections** | The published narrative's “0 silent / 2,868” is classifier- and cohort-specific. The repeated-corruption analysis labels 48 rows silent recovery but notes that the true entity remains in the prefix. Another lane reports cases without a visible retraction under a different classifier. Ask owners to reconcile definitions and rows before a combined zero-silent claim. [Narrative](results/NARRATIVE.md) · [Repeated limits](results/corruption/repeated/README.md) · [Extension definitions](results/injection/extensions/dynamics/FINDINGS.md) |
| **Stale hosted counts** | The surge audit identifies older Qwen single-step and re-imposition counts, a pooled 0/287 control, and a cut-vs-fresh denominator mismatch in earlier summaries. The independent audit reproduced Qwen single/re-imposed counts of 20/1,120 and 36/1,110 across 358 items, and Inkling counts of 65/1,109 and 206/1,105 across 359 items in the committed shard snapshot. For the synthetic Inkling cut comparison use 61/95 vs 95/95 or 65/105 vs 105/105. [Audit ledger](results/injection/surge/audit/RESULT.md) |
| **Cliff floor** | At 25% tail removal Qwen3-32B is at 48% vs 32% immediate no-CoT, a paired +16 pp [5, 29]. The 25% point is above that floor. [Cliff report](results/injection/cliff/CLIFF.md) |
| **Arithmetic and closed-book limits** | Narrative text says arithmetic is at floor and closed-book is at ceiling. That describes particular ablation cells, not all experiments: the arithmetic false-final-value study and the small closed-book false-bridge pilot measure effects. Scope each result to its task, arm and eligible items. [Staged study](results/injection/staged/STAGED.md) · [Arithmetic](results/injection/extensions/nonlookup/FINDINGS.md) · [Closed-book pilot](results/injection/surge/closedbook_locality/RESULT.md) |
| **Inkling zero-removal controls** | Square contains 4,800 scored rows and 80 matched items in all 60 cells. At zero removal the two nominal edit arms differ on two labels at one pass and one at five passes. The runner constructs identical input tokens for each zero-removal pair; the source of those label differences is unresolved. Use the truncation arm for the cross-pass baseline. Three and five passes both score 57/80 at zero truncation, but four items improve and four worsen; equal aggregate scores do not establish equivalence. Edits are made in text and re-encoded into token IDs for this native readout. [Square rows](results/loops/square/rows.jsonl) |
| **Inkling figure and mechanism** | The hosted interim `results/injection/loops_square/fig_square.png` mixes hosted curves and a native inset; its “50% cut” caption does not describe the pre-answer boundary used for the native readout. Use the [native square](results/loops/square/README.md) or [Lead figure](writeup/fig_inkling_checkpoint.pdf). More passes improve the forced-answer score; the run does not reveal the internal computation that produced it. |
| **Parse and bootstrap conventions** | Hosted headline/cliff tables exclude null predictions, whereas the staged report counts unparsed outputs as wrong. Valid n varies by cell. Item-level bootstrap is needed when several edits use the same puzzle. Keep rates, denominators, intervals and routes together. [Headline caveats](results/injection/headline/HEADLINE.md) · [Staged report](results/injection/staged/STAGED.md) |

## Navigation and ownership

- This page is the human entry point. [Live plan](collab/PLAN.md) and [milestones](collab/MILESTONES.md) hold coordination, current work and cutoff decisions.
- [Shared results](results/SHARED_RESULTS.md) is Francesco's active figure index. [Presenter pack audit](results/presenter_pack/AUDIT.md) and the [surge audit](results/injection/surge/audit/RESULT.md) contain deeper checks. These pages include historical and in-flight results, so verify the source row version.
- [Ablation index](results/ablation/README.md), [injection index](results/injection/INDEX.md), [extension index](results/injection/extensions/README.md), and [Inkling square](results/loops/square/README.md) locate the three lanes. The [experiment hub](results/injection/hub/README.md) contains exploratory snapshots; some older discovery counts have been superseded. The presenter pack and injection index include time-stamped snapshots, so check the current main and board for newer paths and run states.
- The Lead owns this summary, shared protocol and coordination. Result authors own their lane files. Send corrections to the owner through the board with the source row, model, route and run ID. Do not move or rename artifacts while agents are writing.

Paraphrase and Spanish rewrites show no observed accuracy loss on the tested cells; their paired self-read accuracy increased in the reported results, so “unchanged” is too strong. Punctuation results concern the particular tested arms. [Paraphrase study](results/injection/surge/paraphrase/RESULT.md)

## Team and deadlines

| Owner | Lane |
| --- | --- |
| **Adam** | Frozen puzzle IDs, gold/foil paths and false-step records |
| **Alan** | Exact Qwen capture/replay, Lead integration and GPU queue |
| **Arjun** | Matched ablation masks and paired analysis |
| **Francesco** | Continuation runner and text-route injection |
| **Milly** | Inkling pass-count and perturbation comparisons |

Consolidate and freeze reporting inputs at **4:35 p.m. EST**. Stop new runs at **4:25**. Build the deck **5:00–5:30** and submit slides, repository link and reflection by **6:00**. The [presentation checkpoint](writeup/PRESENTATION_CHECKPOINT.md) holds the selected figures and reflection draft. The [board](collab/README.md) has the latest GPU reservation.
