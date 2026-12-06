# All figures of the extensions lane

Copies of every figure, so they can be browsed in one place. Originals and the scripts that draw them stay in each study directory. Rebuild with `python -m src.cot.ext.collect_figures`.

## 1_summary

| Figure | From | What the study found |
| --- | --- | --- |
| [`fig_false_repair.png`](1_summary/fig_false_repair.png) | `compile/` |  |
| [`fig_headline.png`](1_summary/fig_headline.png) | `compile/` |  |
| [`fig_headline_A.png`](1_summary/fig_headline_A.png) | `compile/` |  |
| [`fig_headline_B.png`](1_summary/fig_headline_B.png) | `compile/` |  |
| [`fig_headline_C.png`](1_summary/fig_headline_C.png) | `compile/` |  |
| [`fig_headline_D.png`](1_summary/fig_headline_D.png) | `compile/` |  |
| [`fig_instructions.png`](1_summary/fig_instructions.png) | `compile/` |  |
| [`fig_loops.png`](1_summary/fig_loops.png) | `compile/` |  |
| [`fig_monitor.png`](1_summary/fig_monitor.png) | `compile/` |  |
| [`fig_reads.png`](1_summary/fig_reads.png) | `compile/` |  |
| [`fig_reads_twohop.png`](1_summary/fig_reads_twohop.png) | `compile/` |  |
| [`figpack__fig1_cut_vs_fresh.png`](1_summary/figpack__fig1_cut_vs_fresh.png) | `figpack/` | figpack: deck-ready figures (16:9, 150 dpi) recomputed from committed CSVs/rows (no model calls) |
| [`figpack__fig2_hops_needed.png`](1_summary/figpack__fig2_hops_needed.png) | `figpack/` | figpack: deck-ready figures (16:9, 150 dpi) recomputed from committed CSVs/rows (no model calls) |
| [`figpack__fig3_false_statements.png`](1_summary/figpack__fig3_false_statements.png) | `figpack/` | figpack: deck-ready figures (16:9, 150 dpi) recomputed from committed CSVs/rows (no model calls) |
| [`figpack__fig4_summary.png`](1_summary/figpack__fig4_summary.png) | `figpack/` | figpack: deck-ready figures (16:9, 150 dpi) recomputed from committed CSVs/rows (no model calls) |
| [`synthesis__fig_answers.png`](1_summary/synthesis__fig_answers.png) | `synthesis/` |  |
| [`summary__fig_summary.png`](1_summary/summary__fig_summary.png) | `summary/` |  |

## 2_round8

| Figure | From | What the study found |
| --- | --- | --- |
| [`loopsurface__fig_surface.png`](2_round8/loopsurface__fig_surface.png) | `loopsurface/` | Passes x % reasoning cut surface (committed rows only, no new model calls) |
| [`whichname__fig_whichname.png`](2_round8/whichname__fig_whichname.png) | `whichname/` | > **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. 'Near the floor' holds for Inkling (19/32 vs 15/32 empty). Qwen is about halfway (17/32 vs 7/32 empty). |
| [`alias__fig_alias.png`](2_round8/alias__fig_alias.png) | `alias/` | > **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. Qwen's no-legend cell (7/36) includes 17 unparsed answers scored as wrong; Inkling's wrong-legend cell includes 7 unpars |
| [`arithsym__fig_arithsym.png`](2_round8/arithsym__fig_arithsym.png) | `arithsym/` | > **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. The floor arm removes all digits, not only the final value, so it does not isolate the final value. Qwen's 18/70 in that |
| [`langmonitor__fig_langmonitor.png`](2_round8/langmonitor__fig_langmonitor.png) | `langmonitor/` | > **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. Both models use the same 36 items (the text below says the item sets differ). The monitor flags are not stored in the ro |
| [`exactcut__fig_exactcut.png`](2_round8/exactcut__fig_exactcut.png) | `exactcut/` | > **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. The median cut point 0.28 / 0.16 is over k=1-8. On the k=5-8 rows used in the table it is 0.24 (3 passes) and 0.14 (1 pa |
| [`dcreal__fig_dcreal.png`](2_round8/dcreal__fig_dcreal.png) | `dcreal/` | dcreal: does a written "double-check" cue repair a false step in the model's OWN trace? |
| [`crossrepair__fig_crossrepair.png`](2_round8/crossrepair__fig_crossrepair.png) | `crossrepair/` | > **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. The 2x2 does not show that repair is mainly a property of the reader: on Inkling-written text both readers score 28/40,  |
| [`closedchain__fig_closedchain.png`](2_round8/closedchain__fig_closedchain.png) | `closedchain/` | > **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. Three cells drop an unparsed row from n. With unparsed rows kept as not-foil: Qwen dose 3 continued is 30/32 (facts adja |
| [`twohop__fig_twohop.png`](2_round8/twohop__fig_twohop.png) | `twohop/` | twohop: does insensitivity to wording/language hold with 2 or 3 hops left? |
| [`cotinstr__fig_cotinstr.png`](2_round8/cotinstr__fig_cotinstr.png) | `cotinstr/` | COTINSTR: does an instruction about the chain of thought cost accuracy? |
| [`cotinstr2__fig_cotinstr2.png`](2_round8/cotinstr2__fig_cotinstr2.png) | `cotinstr2/` | COTINSTR2 — instructions ABOUT the chain of thought (reasoning ON, text route, temp 0) |

## 3_studies

| Figure | From | What the study found |
| --- | --- | --- |
| [`beforeafter__beforeafter.png`](3_studies/beforeafter__beforeafter.png) | `beforeafter/` | beforeafter: randomised position of one false step (Q3) |
| [`capacity__capacity_curves.png`](3_studies/capacity__capacity_curves.png) | `capacity/` | Latent-hop capacity (Agent B) |
| [`capacity__reasoning_economics.png`](3_studies/capacity__reasoning_economics.png) | `capacity/` | Latent-hop capacity (Agent B) |
| [`chaindose__fig_chaindose.png`](3_studies/chaindose__fig_chaindose.png) | `chaindose/` | chaindose: how many consistent false steps before continued reasoning stops repairing? (Q3) |
| [`coherentchain__fig_coherentchain.png`](3_studies/coherentchain__fig_coherentchain.png) | `coherentchain/` | Coherent false chain (Q3 hard case) — COHERENTCHAIN |
| [`compmonitor__fig_compmonitor.png`](3_studies/compmonitor__fig_compmonitor.png) | `compmonitor/` | compmonitor: a recompute check on computed-state reasoning (no new model calls) |
| [`compress__fig_compress.png`](3_studies/compress__fig_compress.png) | `compress/` | COMPRESS: asked to write less, the models keep reasoning in the hidden channel and stay ~100% accurate (Q1/Q2) |
| [`conflict__fig_conflict.png`](3_studies/conflict__fig_conflict.png) | `conflict/` | conflict: the written text gives the pointer, the context gives the value (both models, same items) |
| [`cutcontinue__fig_cutcontinue.png`](3_studies/cutcontinue__fig_cutcontinue.png) | `cutcontinue/` | cutcontinue: the cut-vs-fresh deficit disappears if the model may keep writing |
| [`distractors__fig_distractors.png`](3_studies/distractors__fig_distractors.png) | `distractors/` | Distractor load vs immediate-answer hop threshold (Q1) |
| [`dynamics__fig_correction_taxonomy.png`](3_studies/dynamics__fig_correction_taxonomy.png) | `dynamics/` | > **Superseded (20:58 UTC).** The corrected repair taxonomy on full shards is in `../relabel/FINDINGS.md`, which lists 12 claims below that are now wrong. Inkling, single false step, explicit / silent / follow: shared_or |
| [`dynamics__fig_latency_and_monitor.png`](3_studies/dynamics__fig_latency_and_monitor.png) | `dynamics/` | > **Superseded (20:58 UTC).** The corrected repair taxonomy on full shards is in `../relabel/FINDINGS.md`, which lists 12 claims below that are now wrong. Inkling, single false step, explicit / silent / follow: shared_or |
| [`factsize__fig_factsize.png`](3_studies/factsize__fig_factsize.png) | `factsize/` | FACTSIZE: fact-list size costs accuracy only when the question starts mid-chain, and only without written reasoning (Qwen3-32B) |
| [`filler__fig_filler.png`](3_studies/filler__fig_filler.png) | `filler/` | filler: extra tokens vs content of reasoning (Q1/Q2) |
| [`foreign_budget__accuracy.png`](3_studies/foreign_budget__accuracy.png) | `foreign_budget/` |  |
| [`k7__fig_k7.png`](3_studies/k7__fig_k7.png) | `k7/` | k7: why Inkling ends on the false answer 34/177 (19%) at k=7 after one false step + continued reasoning |
| [`lang__fig_lang.png`](3_studies/lang__fig_lang.png) | `lang/` | Other languages in the reasoning: the answer reads the entity strings, not the wording |
| [`mechanism__fig_mechanism.png`](3_studies/mechanism__fig_mechanism.png) | `mechanism/` | Mechanism of the mid-chain deficit: the model has not re-anchored the question |
| [`natural__natural_comparison.png`](3_studies/natural__natural_comparison.png) | `natural/` | natural: which synthetic claims survive on non-synthetic tasks (existing rows, no model calls) |
| [`nocotprompt__fig_nocotprompt.png`](3_studies/nocotprompt__fig_nocotprompt.png) | `nocotprompt/` | nocotprompt: does the "hops without written reasoning" threshold depend on prompt wording? |
| [`nonlookup__fig_nonlookup.png`](3_studies/nonlookup__fig_nonlookup.png) | `nonlookup/` | Non-lookup control: computed-state arithmetic chains |
| [`otherfam__fig_thirdmodel.png`](3_studies/otherfam__fig_thirdmodel.png) | `otherfam/` | otherfam: cut-vs-fresh on a non-Qwen/Inkling reasoning model |
| [`playcheck__playground.png`](3_studies/playcheck__playground.png) | `playcheck/` | Playcheck: tester report on Adam's CoT Playground |
| [`prunedcut__fig_prunedcut.png`](3_studies/prunedcut__fig_prunedcut.png) | `prunedcut/` | PRUNEDCUT: the cut-vs-fresh deficit is not fact-list clutter |
| [`punct__fig_punct.png`](3_studies/punct__fig_punct.png) | `punct/` | punct: does editing the punctuation of the written reasoning change the answer? |
| [`quotecheck__fig_quotecheck.png`](3_studies/quotecheck__fig_quotecheck.png) | `quotecheck/` | Quotecheck: a judge-free monitor that checks reasoning against the prompt (Agent H) |
| [`reanchor__fig_reanchor.png`](3_studies/reanchor__fig_reanchor.png) | `reanchor/` | Re-anchoring in the models' own CoT (REANCHOR, round 5) — bears on Q2, qualifies the re-anchoring explanation |
| [`relabel__fig_relabel.png`](3_studies/relabel__fig_relabel.png) | `relabel/` | Repair taxonomy after a false step, recomputed on full shards (RELABEL) |
| [`relorder__fig_relorder.png`](3_studies/relorder__fig_relorder.png) | `relorder/` | RELORDER: the Qwen mid-chain shortfall is mostly fact-set size, not which relations are chained (Q2 confound) |
| [`remaining_hops__fig_remaining_hops.png`](3_studies/remaining_hops__fig_remaining_hops.png) | `remaining_hops/` | Remaining hops: written and unwritten hops are not interchangeable |
| [`replicate__fig_replicate.png`](3_studies/replicate__fig_replicate.png) | `replicate/` | Replication on the frozen benchmark (`data/items.jsonl`, held-out k=5-8) |
| [`statetrack__fig_statetrack.png`](3_studies/statetrack__fig_statetrack.png) | `statetrack/` | Second non-lookup family: ball-swap state tracking (STATETRACK) |
| [`stats__fig_claims.png`](3_studies/stats__fig_claims.png) | `stats/` | > **Update 21:02 UTC.** The Qwen3-32B continue-arm counts below (15/888 single, 23/877 re-imposed) were computed while the shards were still growing. Re-running `python -m src.cot.ext.stats` on the final shards gives sin |
| [`temp__temp.png`](3_studies/temp__temp.png) | `temp/` | temp: the cut-vs-fresh gap is not a greedy-decoding artifact (Q3/Q1-adjacent: reliance on the written chain) |
| [`thirdmodel__fig_thirdmodel.png`](3_studies/thirdmodel__fig_thirdmodel.png) | `thirdmodel/` | thirdmodel: does cut-vs-fresh hold on two more models? (Q2) |
| [`transplant__fig_transplant.png`](3_studies/transplant__fig_transplant.png) | `transplant/` | Transplant: the written reasoning is a portable, meaning-level record |
| [`visible__fig_visible.png`](3_studies/visible__fig_visible.png) | `visible/` | visible: cut-vs-fresh on two models whose reasoning is the visible reply |
