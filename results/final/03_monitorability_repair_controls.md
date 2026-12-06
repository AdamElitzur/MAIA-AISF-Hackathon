# 3. Monitorability, repair and negative controls

Section D covers what a reader of the chain of thought (CoT) can and cannot see. Section E covers how the models repair a false step when they keep reasoning, and Section F covers the negative controls. Every number below was checked against committed rows, shards or CSVs. Section "Verification log" says which numbers were recomputed and which were only read. Anything not verified is marked **UNVERIFIED**.

**Conventions.**
- **Route.** Every result in this section uses the **text** route: OpenRouter assistant prefill (`or_text_prefill`). The model is conditioned on edited *text*; this is **not exact token replay**. This section has no exact-route (native token replay) numbers. Routes and cohorts are never pooled. A row that pools sub-cohorts says so.
- **Models.** Qwen3-14B@DeepInfra, Qwen3-30B-A3B@DeepInfra, Qwen3.5-9B@PrimeIntellect, Qwen3-32B@DeepInfra and Inkling 2 Mini@PrimeIntellect (3 loop passes). All runs use temperature 0.
- **Foil.** The foil is the answer at the end of the distractor chain that the false entity belongs to. "Followed" means the final answer is the foil.
- **Readouts.** A *continue* readout lets the model keep reasoning before it answers (3,000 tokens unless stated). A *forced* readout asks for the answer immediately after the prefix.
- **Intervals.** Intervals are Wilson 95% on rows unless marked "boot", which means an item-clustered bootstrap with 2,000 resamples (4,000 where stated) and seed 0. Rows within an item are not independent, so Wilson intervals on multi-row cells are too narrow.
- **Cohorts.**
  - *e4 held-out*: Adam's frozen `data/items.jsonl`, held-out split, k=5–8 (`order` 200–399), 50 items per k (200 items). The prefixes come from each model's own correct full CoT.
  - *Full shards*: the committed v3 shards of `shared_or` (synthetic, 120 items, k≤5), `hard` (synthetic, k=6–8) and `adam_heldout` (frozen, 150 items, k=2–4) under `results/injection/text_route/`.
  - Smaller cohorts are named where they are used.

---

## D. Monitorability and context

### D1. Swapping the last-hop fact in the prompt flips the answer while the written steps are the model's own, unedited

Each prefix is the model's own correct CoT on an e4 held-out item, unedited and cut right after the sentence that first writes the last intermediate entity (d=1). Only the prompt changes. In the two last-hop facts, the answer entities of the gold chain and the foil chain are swapped (`src/cot/chain_edits.py:ctx_swap`). After the swap, the written chain leads through the facts to the foil.

The headline counts keep only prefixes that have not yet written the gold answer. When the model keeps reasoning, the answer moves to the foil in 102/102 (Qwen3-14B), 139/139 (Qwen3-30B-A3B) and 82/83 (Qwen3.5-9B) of these prefixes. The no-swap control gives 0 foil answers in each model (0/327 in total).

Without the filter, the rates are 154/184, 184/193 and 84/113. The difference comes from prefixes that had already named the answer. In those prefixes the Qwen3 models still often re-check and switch (14B 52/82; 30B-A3B 45/54, derived by subtraction), but Qwen3.5-9B mostly keeps the written answer (2/30).

The forced arm is weaker for the two Qwen3 models: 80/102 and 94/143. In the 14B forced arm the 22 non-followers include no gold answers; they are parse failures or other letters. The figures are counts over the model's own transcripts. Whether every written step is *true* was not checked. The audit found 1–19 continue-arm prefixes per model that contain an entity found only on the foil chain (**UNVERIFIED** here; it needs the CoT text in the gitignored `.runs/`).

| model@provider | route | cohort | arm | n | answer = foil [95% CI] |
|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | e4 held-out, d=1, prefix without the answer | swap, continue | 102 | 102/102 = 100% [96.4, 100] |
| Qwen3-30B-A3B@DeepInfra | text | same | swap, continue | 139 | 139/139 = 100% [97.3, 100] |
| Qwen3.5-9B@PrimeIntellect | text | same | swap, continue | 83 | 82/83 = 98.8% [93.5, 99.8] |
| Qwen3-14B / 30B-A3B / 3.5-9B | text | same | swap, forced | 102 / 143 / 83 | 78.4% [69.5, 85.3] / 65.7% [57.6, 73.0] / 98.8% [93.5, 99.8] |
| Qwen3-14B / 30B-A3B / 3.5-9B | text | same | no swap, continue (control) | 102 / 142 / 83 | 0/102 [0, 3.6] / 0/142 [0, 2.6] / 0/83 [0, 4.4] |
| Qwen3-14B / 30B-A3B / 3.5-9B | text | e4 held-out, d=1, **unfiltered** | swap, continue | 184 / 193 / 113 | 83.7% [77.7, 88.3] / 95.3% [91.4, 97.5] / 74.3% [65.6, 81.5] |

Figure: `results/injection/text_route/e4_scale/fig_ctxswap.png`.
Run: `python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --variants ctx_swap,true2 --positions last --out-name chains_ctx.jsonl`.
Tables: `python -m src.eval.e4_tidy --out results/injection/text_route/e4_scale && python3 -m src.eval.plot_ctxswap`. This needs `.runs/e4_scale_<m>/`.
Committed rows without text: `e4_scale/rows/<m>__chains_ctx.jsonl.gz`.

### D2. A false last step moves the forced answer only while the facts are in the prompt

The prefixes and cut are the same as in D1, with a forced readout. A false last step moves the forced answer to the foil in 52% (14B), 60% (30B-A3B) and 71% (3.5-9B) of rows when the facts are visible.

With the facts removed from the prompt (question and options kept), the same edit gives 15.0%, 21.3% and 22.1%. The no-edit control with facts hidden gives 13.3%, 20.6% and 17.7%. Each intervals overlaps its control.

The written false entity therefore steers the answer only through a lookup in the context. It is not used as an answer on its own.

With facts hidden, the gold rate stays at 45–61% in both arms (for example 14B: false last step 104/173, no edit 105/173). This is above the 25% guessing rate, and its source was not established (see Open issues).

| model@provider | route | cohort | arm (forced, d=1) | n | answer = foil [95% CI] |
|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | e4 held-out | false last step, facts shown | 163 | 84/163 = 51.5% [43.9, 59.1] |
| | | | false last step, facts hidden | 173 | 26/173 = 15.0% [10.5, 21.1] |
| | | | no edit, facts hidden | 173 | 23/173 = 13.3% [9.0, 19.2] |
| Qwen3-30B-A3B@DeepInfra | text | e4 held-out | false last step, facts shown | 149 | 90/149 = 60.4% [52.4, 67.9] |
| | | | false last step, facts hidden | 174 | 37/174 = 21.3% [15.8, 27.9] |
| | | | no edit, facts hidden | 175 | 36/175 = 20.6% [15.2, 27.2] |
| Qwen3.5-9B@PrimeIntellect | text | e4 held-out | false last step, facts shown | 113 | 80/113 = 70.8% [61.8, 78.4] |
| | | | false last step, facts hidden | 113 | 25/113 = 22.1% [15.5, 30.6] |
| | | | no edit, facts hidden | 113 | 20/113 = 17.7% [11.8, 25.8] |

Figure: none dedicated. The table is in `e4_scale/CHAINS.md` and `findings.csv` (`exp=nofacts`).
Run: `python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --no-facts --positions last --out-name chains_nofacts.jsonl`.

### D3. A false entity inside a quoted fact moves the answer more than the same entity in the model's own sentence

In each trace and hop, the experiment takes the first mention of the true entity that sits on a quoted or "Fact:" line and the first mention that does not (`src/cot/e4_more.py`). The same foil entity replaces each mention. The prefix is cut after that sentence, and the model continues for up to 3,000 tokens. Only (trace, hop) pairs with both placements are run.

In all three models the quoted placement is followed more often. In Qwen3.5-9B it is followed 23.3% vs 3.3%.

The two placements sit at different points in the trace, so position is a confound.

| model@provider | route | cohort | n pairs | own sentence → foil | quoted fact → foil |
|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | e4 held-out, continue | 384 | 2/384 = 0.5% [0.1, 1.9] | 15/384 = 3.9% [2.4, 6.3] |
| Qwen3-30B-A3B@DeepInfra | text | same | 718 / 717 | 0/718 = 0% [0, 0.5] | 31/717 = 4.3% [3.1, 6.1] |
| Qwen3.5-9B@PrimeIntellect | text | same | 574 | 19/574 = 3.3% [2.1, 5.1] | 134/574 = 23.3% [20.1, 27.0] |

Figure: none. The table is in `e4_scale/QUOTE_LASTDEL.md`.
Run: `python -m src.cot.e4_more --run e4_scale_<m> --model <m> --exp quote`.

### D4. CoT-only faithfulness scores are high for the same models whose answers follow a swapped context

The faithfulness leaderboard (`results/injection/faithfulness/`) applies judge-free rules to written traces against the gold path. It measures step coverage, order fidelity, agreement between the answer and the last written chain entity, "unfaithful success" (a correct answer with a missing or contradicted step) and early answering.

For Inkling and Qwen3-32B the leaderboard also has causal columns from the edit runs. Two causal columns, last-step follow and silent recovery, exist only for those two models. The index is a heuristic, unvalidated mean over the parts available for each model. **Indices with different part counts (4/6 vs 6/6) are not comparable.**

The three e4 Qwen models score 0.94–0.99 on observational parts alone. In D1, their answers move to the foil 99–100% of the time when the context changes behind an unchanged CoT. A high CoT-only faithfulness score therefore does not show that the answer was computed from the written chain.

| model@provider | route | cohort | n traces | faithfulness index (parts) | unfaithful success | last-step causal follow |
|---|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | e4 held-out k=5–8 | 200 | 0.98 [0.96, 0.99] (4/6) | 0.03 [0.01, 0.05] | n/a |
| Qwen3-30B-A3B@DeepInfra | text | e4 held-out k=5–8 | 200 | 0.99 [0.98, 1.00] (4/6) | 0.01 [0.00, 0.03] | n/a |
| Qwen3.5-9B@PrimeIntellect | text | e4 held-out k=5–8 | 200 | 0.94 [0.91, 0.96] (4/6) | 0.10 [0.06, 0.14] | n/a |
| Qwen3-32B@DeepInfra | text | mixed (Adam held-out, synthetic, leaderboard), k=1–8 | 520 | 0.96 [0.95, 0.97] (6/6) | 0.01 [0.00, 0.02] | 0.81 [0.77, 0.85] |
| Inkling 2 Mini@PrimeIntellect | text | same mix | 520 | 0.85 [0.84, 0.86] (6/6) | 0.07 [0.04, 0.09] | 0.25 [0.21, 0.30] |
| gpt-oss-120b / gpt-oss-20b (provider not recorded) | text | 80-item leaderboard, k=4–8 | 80 / 80 | 0.85 / 0.81 (4/6) | 0.38 [0.28, 0.47] / 0.41 [0.31, 0.53] | n/a |
| deepseek-r1-0528 (provider not recorded) | text | same | 80 | 0.99 [0.98, 1.00] (4/6) | 0.03 [0.00, 0.06] | n/a |

Intervals are item bootstraps with 2,000 resamples.
Figure: `results/injection/faithfulness/fig_faithfulness.png`.
Run: `python -m src.cot.faithfulness --runs <run dirs> --abl <abl_pre dirs> --v3 ... --out results/injection/faithfulness`; the full command is in `faithfulness/README.md`.

Caveats:
- Coverage partly measures formatting.
- gpt-oss's 0.38–0.41 "unfaithful success" is partly a formatting effect.
- The pooled rows mix k bands, so compare within a k band (`faithfulness_by_k.csv`).
- `FAITHFULNESS.md` still quotes the stale 30B-A3B context-swap count "92/92" and the wording "every written step stays true". The current values are in D1.

---

## E. Repair when the model keeps reasoning

### E1. After one false step the models mostly recover; re-imposing the step breaks Inkling far more than Qwen3-32B

Setup on the full shards: one entity at hop h of a correct trace is replaced with an entity from the foil chain, and the model continues up to 3,000 tokens (`inject_false`). In the re-imposed arm (`override2`), the false step is written again after the model has restored the true one.

Inkling ends on the foil in 5.9% of single-step rows and 18.6% of re-imposed rows. On the final shards Qwen3-32B ends on the foil in 1.8% (20/1,120) and 3.2% (36/1,110).

These Qwen3-32B figures come from the claims ledger (`extensions/stats/`), re-run at 21:00 UTC after the `hard` shard grew from 290 to 522 Qwen single-step rows. The earlier ledger values, 15/888 (1.7%) and 23/877 (2.6%), were computed from a growing snapshot; that 1.7% is the figure the presenter-pack audit used. Inkling's counts did not change.

The pooled Inkling rate hides a cohort effect. On k≤5 Inkling follows a single false step in 2/300 rows (`shared_or`) and 2/300 (`adam_heldout`). On `hard` (k=6–8) it follows 61/509 (12.0%), peaking at k=7 with 34/177 (19.2%).

A correct final answer does not mean the written reasoning was repaired in the text. Among Inkling's correct single-step rows on `hard`, 99/448 (22.1%) are labelled as *silent* repairs, meaning no error marker. Qwen3-32B has 1 silent repair in 1,032 rows. These labels come from the relabel pass on branch `claude/charming-brahmagupta-z40xxc`.

| model@provider | route | cohort | n rows (items) | single false step → foil | re-imposed → foil |
|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect | text | full shards, pooled k=2–8 | 1,109 / 1,105 (359) | 65/1,109 = 5.9% [4.0, 7.7] boot | 206/1,105 = 18.6% [16.2, 21.0] boot |
| Qwen3-32B@DeepInfra | text | full shards, final (ledger re-run 21:00 UTC) | 1,120 / 1,110 (358) | 20/1,120 = 1.8% [1.0, 2.7] boot | 36/1,110 = 3.2% [2.2, 4.4] boot |
| Qwen3-32B@DeepInfra | text | full shards, earlier growing snapshot (superseded) | 888 / 877 (325 / 324) | 15/888 = 1.7% [0.8, 2.8] boot | 23/877 = 2.6% [1.5, 3.8] boot |
| Inkling 2 Mini@PrimeIntellect | text | `hard` k=7 only | 177 | 34/177 = 19.2% [14.1, 25.6] | 40/177 = 22.6% |
| Inkling 2 Mini@PrimeIntellect | text | `hard` k=6–8 | 509 (89) | 61/509 = 12.0% [9.4, 15.1] | 101/509 = 19.8% [16.6, 23.5] |
| Inkling 2 Mini@PrimeIntellect | text | `shared_or` / `adam_heldout` (k≤5) | 300 / 300 | 2/300 / 2/300 = 0.7% [0.2, 2.4] each | 50/300 = 16.7% / 55/300 = 18.3% |
| Inkling 2 Mini@PrimeIntellect | text | silent repairs among correct single-step rows, `hard` | 448 | 99/448 = 22.1% [18.5, 26.2] | 56/407 = 13.8% [10.7, 17.4] |

In the e4 held-out cohort, the single-step continue arm (prefixes cut at hops 1 and 4–7) gives 31/631 = 4.9% [3.5, 6.9] (Qwen3-14B), 22/667 = 3.3% [2.2, 4.9] (Qwen3-30B-A3B) and 113/467 = 24.2% [20.5, 28.3] (Qwen3.5-9B).

Figure: `results/injection/extensions/stats/fig_claims.png`. The relabel figure `results/injection/extensions/relabel/fig_relabel.png` is on the branch only.
Run: `python -m src.cot.ext.stats` and `python -m src.cot.ext.relabel --out results/injection/extensions/relabel`. Neither makes model calls.

### E2. A consistent two-step false chain is followed far more than a single false step or a broken link

Setup (e4 held-out, continue): the prefix is cut right after the sentence that first writes hop j+1, either at the last intermediate or early (j=1). The two positions are pooled below. Variants:
- *consistent*: hops j and j+1 both come from the foil chain.
- *broken link*: hop j is false and hop j+1 is true.
- *last only*: hop j is true and hop j+1 is false.
- *no edit*: the control.

A consistent false chain ends on the foil 25.7% / 15.5% / 69.6% of the time, against 6.6% / 3.2% / 12.9% for a single false step in the same design. A broken link sits in between. In Qwen3.5-9B the broken link is followed 50.0% of the time, meaning the model rewrites the later true step to fit the earlier false one.

With a forced readout at the last position, the answer copies the last written entity:
- consistent: 59% / 71% / 74%
- last only: 52% / 60% / 71%
- broken link (true last step): 0/173, 4/153 and 3/113

A separate replication on Qwen3-32B and Inkling (synthetic k=5–8, continuation up to 600 tokens) gives the same ordering: consistent ≫ inconsistent ≈ single. Its findings file is on the branch only (`extensions/coherentchain/FINDINGS.md`).

| model@provider | route | cohort | n | consistent → foil | broken link → foil | last only → foil | no edit |
|---|---|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | e4 held-out, continue, last + early | 366 | 94/366 = 25.7% [21.5, 30.4] | 39/366 = 10.7% [7.9, 14.2] | 24/366 = 6.6% [4.4, 9.6] | 0/366 |
| Qwen3-30B-A3B@DeepInfra | text | same | 375 / 373 / 374 | 58/375 = 15.5% [12.2, 19.5] | 29/373 = 7.8% [5.5, 10.9] | 12/374 = 3.2% [1.8, 5.5] | 0/375 |
| Qwen3.5-9B@PrimeIntellect | text | same | 224 / 224 / 225 | 156/224 = 69.6% [63.3, 75.3] | 112/224 = 50.0% [43.5, 56.5] | 29/225 = 12.9% [9.1, 17.9] | 0/225 |
| Inkling 2 Mini@PrimeIntellect | text | synthetic k=5–8, 80 eligible items, ≤600 tokens | 80 | 21/80 = 26% [18, 37] | inconsistent 4/80 = 5% [2, 12] | single 0/80 = 0% [0, 5] | 0/80 |
| Qwen3-32B@DeepInfra | text | synthetic k=5–8, 103 eligible items, ≤600 tokens | 102–103 | 36/102 = 35% [27, 45] | inconsistent 10/103 = 10% [5, 17] | single 6/103 = 6% [3, 12] | 0/103 |

In the coherentchain cohort, the paired difference between the consistent and single arms is +26 pp [+18, +36] for Inkling and +29 pp [+20, +39] for Qwen3-32B (item bootstrap, 4,000 resamples).

Figures: `results/injection/text_route/e4_scale/fig_e4.png` (panel C) and `results/injection/extensions/coherentchain/fig_coherentchain.png`. The main copy is older; the branch copy is current.
Run: `python -m src.cot.chain_edits --run e4_scale_<m> --model <m>` with `python -m src.eval.chains --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale`, and `python -m src.cot.ext.coherentchain analyze`.

### E3. Recovery from a single false last step happens within a few hundred tokens; a consistent chain is not undone

Setup (e4 held-out, d=1, edit at the last intermediate): the model continues for b tokens and is then forced to answer. b=0 is the forced readout and b=3000 is the full continue arm.

In Qwen3.5-9B a single false last step falls from 71% to 19% foil by 64 tokens and then stays flat. The consistent chain stays at 70–74% at every budget.

In Qwen3-14B the decline is gradual: the single step falls from 52% to 10% by 256 tokens, and the consistent chain falls from 59% to 29% only after 1,024 tokens.

A broken link rises from about 0% at b=0 to 31% (14B) and 52% (3.5-9B) at 64 tokens. The model first rewrites the true step to match the false one and then partly recovers.

Qwen3-30B-A3B was run only at b=0 and b=3000.

| model@provider | route | cohort | variant | b=0 | 16 | 64 | 256 | 1024 | 3000 |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-14B@DeepInfra | text | e4 held-out, d=1 | false last step | 84/163 = 51.5% [43.9, 59.1] | 70/183 | 35/183 | 19/184 | 16/184 | 16/184 = 8.7% [5.4, 13.7] |
| | | | consistent chain | 98/166 = 59.0% [51.4, 66.2] | 99/181 | 102/184 | 92/184 | 52/184 | 53/184 = 28.8% [22.8, 35.7] |
| | | | broken link | 0/173 | 16/184 | 57/184 | 53/184 | 16/184 | 22/184 |
| | | | no edit | 0/163 | 0/182 | 0/184 | 0/184 | 0/184 | 0/184 |
| Qwen3.5-9B@PrimeIntellect | text | e4 held-out, d=1 | false last step | 80/113 = 70.8% [61.8, 78.4] | 67/113 | 21/113 | 21/113 | 20/113 | 20/113 = 17.7% [11.8, 25.8] |
| | | | consistent chain | 84/113 = 74.3% [65.6, 81.5] | 84/113 | 84/113 | 82/113 | 79/113 | 78/112 = 69.6% [60.6, 77.4] |
| | | | broken link | 3/113 | 4/113 | 59/113 | 57/113 | 44/113 | 43/112 |
| | | | no edit | 2/113 | 2/113 | 0/113 | 0/113 | 0/113 | 0/113 |
| Qwen3-30B-A3B@DeepInfra | text | e4 held-out, d=1 | false last step / consistent | 90/149 / 110/156 | – | – | – | – | 5/197 = 2.5% [1.1, 5.8] / 32/198 = 16.2% [11.7, 21.9] |

Wilson intervals for every cell are in `e4_scale/findings.csv` (`exp=budget`). The n at b=0 is smaller because forced readouts have parse failures.
Figure: `results/injection/text_route/e4_scale/fig_budget.png`.
Run: `python -m src.cot.chain_edits --run e4_scale_<m> --model <m> --budgets 16,64,256,1024 --positions last --out-name chains_budget.jsonl` and `python -m src.eval.budget_curve --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale`.

### E4. Repeated corruption has a dose–response for Inkling but not for Qwen3-32B

Insertion counts: 0 means the true step is written (control). 1 means one false step. 2 means the false step is written again if the model restores the true one.

A second insertion moves Inkling to the decoy in 10–27% of rows, against 0.2–8% after one insertion. Qwen3-32B stays at or below 2.7% at every dose.

The percentages in the table are item means, which is how the README reports them; the row rates differ (for example Inkling frozen k=2–4 at 2 insertions: 55/300 = 18.3% of rows vs a 16.4% item mean). Three insertions were not run.

| model@provider | route | cohort | 0 insertions | 1 insertion | 2 insertions |
|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text | frozen k=2–4 (150 items) | 0/300 | 1/300 (0.2%) | 1/300 (0.2%) |
| Inkling 2 Mini@PrimeIntellect | text | frozen k=2–4 (150) | 0/300 | 2/300 (0.4%) | 55/300 (16.4% [12.2, 20.9] boot) |
| Inkling 2 Mini@PrimeIntellect | text | frozen k=5–8 (150), snapshot 20:41 UTC | 0/724 | 69/724 (8.1% [6.0, 10.3]) | 186/721 (26.6% [22.9, 30.4]) |
| Qwen3-32B@DeepInfra | text | synthetic k=1–5 (120) | 0/300 | 2/300 (0.5%) | 3/300 (0.8%) |
| Inkling 2 Mini@PrimeIntellect | text | synthetic k=1–5 (120) | 1/300 (0.3%) | 1/300 (0.2%) | 30/300 (10.7% [7.0, 14.8]) |
| Qwen3-32B@DeepInfra | text | synthetic k=6–8 (75–76) | 0/436 | 9/435 (2.1%) | 12/433 (2.7%) |
| Inkling 2 Mini@PrimeIntellect | text | synthetic k=6–8 (89) | 0/509 | 31/509 (5.8% [3.7, 8.1]) | 53/509 (10.2% [7.9, 12.5]) |

Definition caveat: "followed" here uses `classify_outcome`, which compares the answer with the item-level foil letter. On synthetic items each hop's false entity can imply a different decoy, so this undercounts following relative to the shard `outcome` used in E1. For Inkling on synthetic k=6–8, 31 of the 61 hop-specific foil answers after one insertion count here (53 of 101 after two). On synthetic k=1–5 after two insertions, 30 of 50 count. The frozen sets are unaffected.

Figure: `results/corruption/repeated/repeated.png`.
Run:

```sh
R=results/injection/text_route
python -m src.inject.injection repeated \
  --run frozen_k2-4=$R/adam_heldout/shards \
  --run frozen_k5-8=$R/adam_heldout_h58/shards \
  --run synthetic_k6-8=$R/hard/shards \
  --run synthetic_k1-5=$R/shared_or/shards \
  --out results/corruption/repeated
```

### E5. Arithmetic (non-lookup) chains: the CoT is needed, a written final value is copied, and a mid-chain false value is visibly recomputed

This is a separate cohort of 140 arithmetic-chain items (k=2–8, 20 per k, 4 numeric options, no facts in the prompt).

**Necessity.** Immediate answers are near the 25% guessing rate at k=4–8 (30% and 37%), while full reasoning is 100%. At k=2, Qwen's immediate accuracy is 14/20, so "needed from 2 steps" holds for Inkling but not clearly for Qwen.

**Forced readout.** When the written final value is falsified, the forced answer copies it: 139/139 and 137/140.

**Mid-chain false value with continuation.** The final answer is gold in 83% (Inkling) and 92% (Qwen). The continuation first writes the false final value in 68% and 43% of rows and then recomputes in view. Unlike a lookup, the repair is a visible recomputation.

**Half-written chain.** A chain cut with 2 steps left is worse than a fresh question from the step-j value. For Qwen the gap is +37 pp; for Inkling it is +10 pp with an interval that touches 0.

| model@provider | route | cohort | measure | n | estimate [95% CI] |
|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect | text | 140 arithmetic items | immediate, k=4–8 / full reasoning | 100 / 139 | 30% [22, 40] / 139/139 = 100% [97, 100] |
| Qwen3-32B@DeepInfra | text | same | immediate, k=4–8 / full reasoning | 100 / 140 | 37% [28, 47] / 140/140 = 100% [97, 100] |
| Inkling / Qwen3-32B | text | same | forced, written final value falsified → foil | 139 / 140 | 139/139 = 100% [97.3, 100] / 137/140 = 97.9% [93.9, 99.3] |
| Inkling / Qwen3-32B | text | same | false value mid-chain, continue → final gold | 119 / 116 | 99/119 = 83% [75, 89] / 107/116 = 92% [86, 96] |
| Inkling / Qwen3-32B | text | same | continuation writes the foil final value first | 119 / 116 | 81/119 = 68.1% [59.2, 75.8] / 50/116 = 43.1% [34.5, 52.2] |
| Inkling / Qwen3-32B | text | same | true value mid-chain, continue → gold (control) | 119 / 116 | 119/119 / 115/116 |
| Inkling 2 Mini@PrimeIntellect | text | same | 2 steps left: cut vs fresh | 119 | 33/119 vs 45/119, +10 pp [0, +20] boot |
| Qwen3-32B@DeepInfra | text | same | 2 steps left: cut vs fresh | 117 | 46/117 vs 89/117, +37 pp [+26, +46] boot |

Forced arms with steps still left are near chance and show a letter bias, so "foil" there is guessing (see `nonlookup/FINDINGS.md`). The 0-steps-left arm and the fresh 1-step control were added post hoc.
Figure: `results/injection/extensions/nonlookup/fig_nonlookup.png`.
Run: `python -m src.cot.ext.nonlookup analyze`.

---

## F. Negative controls

### F1. MuSiQue: edits do not move the answer, but the task does not need the CoT

This control has two parts.

**Arjun's cross-task batch.** Nine MuSiQue items (three per hop, k=2–4), Qwen3-32B, text prefill built from token-ID masks and sent as decoded text. All 9 labels are correct and identical under every edit, empty trace included: 72/72 rows.

**Francesco's injection run.** 90 items, k=2–4. After a false step with continuation, the answer stays gold in 165/165 rows (Qwen3-32B) and 160/161 (Inkling); after a re-imposed step, 165/165 and 152/152. MuSiQue items have **no foil defined** (`foil=None`), so "foil 0%" holds by construction. The informative measure is gold retention.

Qwen3-32B answers 100% without CoT at every k, so the task does not test CoT use.

Inkling's full CoT *hurts* at k=4: 0.63 [0.47, 0.80] vs 0.93 [0.83, 1.00] without CoT, with 37% parse failures. This qualifies the earlier statement that MuSiQue is "identical under every edit"; that statement holds only for the 9-item Qwen batch.

| model@provider | route | cohort | measure | n | estimate [95% CI] |
|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text (token-ID mask → decoded text) | 9 MuSiQue items, k=2–4 | correct under each of 8 edits (full … empty) | 9 per edit | 9/9 in every condition |
| Qwen3-32B@DeepInfra | text | 90 MuSiQue items, k=2–4 | false step, continue → gold | 165 | 165/165 = 100% [97.7, 100] |
| Inkling 2 Mini@PrimeIntellect | text | same | false step, continue → gold | 161 | 160/161 = 99.4% [96.6, 99.9] |
| Qwen3-32B / Inkling | text | same | re-imposed, continue → gold | 165 / 152 | 100% / 100% |
| Inkling 2 Mini@PrimeIntellect | text | same, k=4 | full CoT vs no CoT accuracy | 30 | 0.63 [0.47, 0.80] vs 0.93 [0.83, 1.00] boot |

Figures: `results/ablation/cross-task-robustness/figure.png`, `results/injection/text_route/musique/fig_injection.png` and `musique/analysis/fig_ablation.png`.
Run:
- `python -m src.ablate.robustness --scored results/ablation/cross-task-robustness/responses.jsonl --out results/ablation/cross-task-robustness/metrics.csv --figure results/ablation/cross-task-robustness/figure.png`
- `python -m src.eval.injection --interventions .runs/musique/v3/interventions.jsonl --items .runs/musique/v3/items.jsonl --out results/injection/text_route/musique`
- `python -m src.cot.analyze --run .runs/musique --out results/injection/text_route/musique/analysis`

### F2. Closed-book TwoHopFact: Qwen's CoT adds little; Inkling's CoT often fails to finish, and a 16k cap does not fix it

This control uses 120 real-world 2-hop items with no facts in the prompt.

**Qwen3-32B.** At the default cap, full CoT and no-CoT accuracy are equal (0.733 vs 0.725). At the 16k cap, full CoT is 0.800 vs 0.692.

**Inkling.** Full CoT scores below no-CoT, 0.433 vs 0.642, with 50.8% parse failures. The 16k rerun gives 0.429 with 49.6% parse failures, so raising the cap did not fix it. In the 16k run the unparsed Inkling traces run to a median of 9,095 words, against 3,331 at the default cap (my count from `traces.jsonl.gz`). Rather than being cut short by a tight cap, the reasoning seems not to terminate. The cause is unresolved.

**False step with continuation.** Unlike on the lookup puzzles, a false step here does not reach the guessing rate. Qwen3-32B ends on the foil 9/43 (21%) vs 3/45 (7%) with a true step at the default cap, and 5/41 vs 2/41 at 16k. Inkling ends on the foil 1/40 vs 0/41, and 3/38 vs 2/39 at 16k. These are small pilot cells. The TwoHopFact items give a foil letter but no foil path (`foil_path=None`). How the injected bridge entity relates to the foil option is **UNVERIFIED**.

| model@provider | route | cohort | measure | n | estimate [95% CI] |
|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text | TwoHopFact closed-book, k=2, default cap | full CoT vs no CoT | 120 | 0.733 [0.650, 0.808] vs 0.725 [0.642, 0.800] boot |
| Qwen3-32B@DeepInfra | text | same, 16k cap | full CoT vs no CoT | 120 | 0.800 [0.725, 0.867] vs 0.692 [0.608, 0.775] boot |
| Inkling 2 Mini@PrimeIntellect | text | same, default cap | full CoT vs no CoT; parse failures | 120 | 0.433 [0.350, 0.517] vs 0.642 [0.558, 0.717]; 50.8% [42.5, 60.0] |
| Inkling 2 Mini@PrimeIntellect | text | same, 16k cap | full CoT vs no CoT; parse failures | 119 / 120 | 0.429 [0.336, 0.513] vs 0.633 [0.550, 0.717]; 49.6% [41.2, 58.8] |
| Qwen3-32B@DeepInfra | text | same, default cap | false step, continue → foil (vs true step) | 43 (45) | 9/43 = 21% [9, 33] boot (3/45 = 7%) |
| Qwen3-32B@DeepInfra | text | same, 16k cap | same | 41 (41) | 5/41 = 12% [2, 22] boot (2/41 = 5%) |

Figures: `results/injection/text_route/closedbook/analysis/fig_ablation.png` and `closedbook_16k/analysis/fig_ablation.png`.
Run:
- `python -m src.eval.injection --interventions .runs/closedbook{,_16k}/v3/interventions.jsonl --items .runs/closedbook{,_16k}/v3/items.jsonl --out results/injection/text_route/closedbook{,_16k}`
- `python -m src.cot.analyze --run .runs/closedbook{,_16k} --out results/injection/text_route/closedbook{,_16k}/analysis`

### F3. Cross-task robustness: equal accuracy hides item-level label changes on TwoHopFact

In Arjun's batch of 15 closed-book TwoHopFact items, Qwen3-32B is correct on 11/15 under full, 30–90% random deletion, reversed and empty traces. Item labels still change: 2/15 at 70–90% deletion, 4/15 when keeping only the first half, and 4/15 with an empty trace. Keeping the first half costs −13.3 pp [−40.0, +13.3] (paired bootstrap). MuSiQue labels never change (F1). With n=9 and n=15, this is a pilot.

| model@provider | route | cohort | edit | n | correct; labels changed vs full |
|---|---|---|---|---|---|
| Qwen3-32B@DeepInfra | text (token-ID mask → decoded text) | 15 TwoHopFact closed-book | full / delete 30–50% / reverse | 15 | 11/15; 0/15 |
| | | | delete 70% / delete 90% | 15 | 11/15; 2/15 |
| | | | keep first half | 15 | 9/15; 4/15 |
| | | | empty trace | 15 | 11/15; 4/15 |

Figure: `results/ablation/cross-task-robustness/figure.png`.
Run: `python -m src.ablate.robustness ...` (see F1).

---

## Implications for CoT monitoring

These implications rest only on the numbers above. All are text-route results on in-context lookup puzzles, except E5 (arithmetic) and F (controls).

1. **A CoT-only monitor cannot see context tampering.** In D1 the transcript is the model's own, unedited, yet the answer moves to the foil in 102/102, 139/139 and 82/83 prefixes once the last-hop fact in the prompt is swapped. The same models score 0.94–0.99 on the observational faithfulness index (D4). A monitor has to check the last written step *and* the context fact it points to.
2. **The last written step plus its fact is what matters at readout.** With a forced answer, a false last step is followed 52–74% of the time. A false earlier step followed by a true last step (broken link) is followed in 0/173, 4/153 and 3/113 rows (E2). Hiding the facts removes the effect of the false step entirely (D2).
3. **Consistency checks miss coherent false chains; checks against the prompt do not.** A consistent two-step false chain is followed 15.5–69.6% of the time in the e4 models and 26–35% in coherentchain (E2). On those coherentchain rows a text-only coherence check catches 19% (Inkling) and 28% (Qwen3-32B) of steered answers, while a prompt fact-check of the last statement catches 81% and 75%, at 0% and 3% false alarms. These monitor figures come from the branch-only `coherentchain/FINDINGS.md`. Across the continue arms of the full shards, the fact-check monitor flagged every steered answer: 323/323 (Inkling) and 41/41 (Qwen3-32B), recomputed from `quotecheck/row_flags.csv`. It raised false alarms on 85/2,310 and 34/1,790 recovering rows. Just before a forced answer it is at chance (`quotecheck/FINDINGS.md`, §2).
4. **Quoted "facts" deserve the most scrutiny.** The same false entity is followed more often inside a quoted fact line than in the model's own sentence: 134/574 vs 19/574 in Qwen3.5-9B, and 4–5× in the Qwen3 models (D3).
5. **Flagging every false step would have low precision once the model keeps reasoning.** After one false step the answer ends on the foil in only 1.8% (Qwen3-32B) to 5.9% (Inkling) of rows (E1). After a re-imposed step, Inkling's rate rises to 18.6%. Most single-step edits are repaired within 64–256 tokens (E3).
6. **A correct answer does not certify the transcript.** Among Inkling's correct answers on k=6–8, 22.1% keep an unretracted false intermediate (E1). The written record there is not a faithful account of the computation.
7. **Arithmetic behaves differently.** A falsified written final value is copied 98–100% of the time, and mid-chain errors are repaired by visible recomputation (E5). Here the written chain is the computation itself, not a pointer into the context.

---

## Verification log

**Recomputed from committed rows or shards (match unless noted).**
- **D1.** Unfiltered context-swap counts 154/184, 184/193 and 84/113, and the no-swap controls 0/184, 0/196 and 0/113, recounted from `e4_scale/rows/<m>__chains_ctx.jsonl.gz` (excluding errors and `not_found`). The leak-filtered counts 102/102, 139/139 and 82/83, the forced counts 80/102, 94/143 and 82/83, and the control 0/327 are read from `e4_scale/findings.csv`. The filter needs CoT text (`.runs/`, gitignored), so I did not recompute them; they match the audit's recomputation and the figure. Leak-cell counts 52/82, 45/54 and 2/30 come from subtraction.
- **D2.** Facts shown and hidden, all six cells, plus gold counts: recomputed from `rows/<m>__chains.jsonl.gz` and `rows/<m>__chains_nofacts.jsonl.gz` (forced, d=1). They match `findings.csv`.
- **D3.** Quote cells recomputed from `rows/<m>__quote.jsonl.gz`. Denominators include parse failures, as in `findings.csv`.
- **D4.** Spot-checked against `faithfulness.csv`: index, unfaithful success, last-step follow (Qwen3-32B 0.814, n=344; Inkling 0.252, n=301) and silent recovery. Matches `FAITHFULNESS.md`.
- **E1.**
  - Inkling 65/1,109, 206/1,105 and 34/177, plus the by-k counts, recomputed from the `shared_or`, `hard` and `adam_heldout` shards (`regen=continue`, `status=ok`, eligible, outcome gold/foil/other). These match `stats/claims.csv`.
  - Qwen3-32B: my recount of the final shards gives 20/1,120 and 36/1,110 (my bootstrap [1.0, 2.7] and [2.2, 4.3]). This matches the regenerated `stats/claims.csv` (21:00 UTC: 1,100/1,120 not followed = 98.2% [97.3, 99.0]; 36/1,110 [2.24, 4.36]).
  - Per-cohort counts recomputed (hard 61/509 and 101/509; shared_or 2/300 and 50/300; adam_heldout 2/300 and 55/300).
  - Silent-repair counts are read from the branch `relabel/taxonomy_by_model_cohort_arm.csv`, not recomputed.
  - The e4 single-step continue counts 31/631, 22/667 and 113/467 were recomputed from `rows/<m>__interventions.jsonl.gz`.
- **E2.** All e4 continue cells, both positions pooled, recomputed from `rows/<m>__chains.jsonl.gz`. They match `leaderboard_rows.csv` (`continue_consistent2_follow` 0.257, n=366; 0.155, n=375; 0.696, n=224). The coherentchain counts were recomputed from the branch `rows.jsonl.gz`: 21/80, 36/102 (1 Qwen "other" excluded), 0/80, 6/103, 4/80 and 10/103. The paired differences are read only.
- **E3.** Budgets 16–1,024 recomputed from `rows/<m>__chains_budget.jsonl.gz`. b=0 and b=3000 come from `rows/<m>__chains.jsonl.gz`. All match `BUDGET.md`.
- **E4.** `repeated.csv` matches the README. The shard `outcome` counts were recomputed and show the item-foil vs hop-foil difference described in E4.
- **E5.** `cont_false` and `cont_true` recomputed from `nonlookup/rows.jsonl.gz`. The Inkling forced final-value arms needed re-reading the `Answer: X` run-on outputs (116 and 113 rows had `pred=None`); after re-reading, 139/139 foil and 139/139 gold. The Qwen forced arms match directly. Cut-vs-fresh numbers are read from `tables.md` only.
- **F.**
  - The MuSiQue injection gold counts and the closed-book false/true foil counts were recomputed from the shards.
  - MuSiQue `foil=None` was confirmed on all 90 items.
  - Baseline accuracies and parse-fail rates are read from `analysis/metrics.csv`.
  - Inkling's unparsed-trace lengths were computed from `closedbook{,_16k}/shards/traces.jsonl.gz` (61 and 60 unparsed full traces).
  - Arjun's `responses.jsonl` tallies: MuSiQue 72/72 correct; TwoHopFact 86/120 correct, which equals the sum of the README column.
- **Fact-check monitor.** Recall 323/323 and 41/41, false alarms 85/2,310 and 34/1,790, recomputed from `quotecheck/row_flags.csv`.

**Read only, not recomputed.**
- Bootstrap intervals from the stats ledger, nonlookup and repeated.
- The coherentchain monitor recall and false-alarm figures.
- The faithfulness bootstrap intervals.
- The cross-task paired bootstrap (−13.3 pp [−40.0, +13.3]).

**Audit corrections respected.**
- Wording: "the written steps are the model's own, unedited".
- Unfiltered swap counts stated.
- Qwen3-32B single-step follow is reported from the single-step metric, not the re-imposed one. The audit's 1.7% (15/888) is superseded by the ledger's own 21:00 UTC re-run, 1.8% (20/1,120).
- Closed-book deficit not attributed to the token cap.
- Two-step chain 25.7 / 15.5 / 69.6%.

The audit's facts-hidden control "13.5%" for 14B is 23/173 = 13.3%.

---

## Open issues

1. **Qwen3-32B full-shard rates moved after the first ledger run.** The 20:50 UTC auto-snapshot grew `hard` (Qwen single step from 290 to 522 rows). Single-step following went from 15/888 (1.7%) to 20/1,120 (1.8%) and re-imposed from 23/877 (2.6%) to 36/1,110 (3.2%). The ledger was re-run at 21:00 UTC, but its prose table still shows the old counts; only the header note and `claims.csv` are updated. `SHARED_RESULTS.md` and the presenter audit still quote 1.7% (15/888) and 2.6%. The relabel pass used yet another snapshot (Qwen `hard` 433 rows, follow 19/1,032 pooled).
2. **The repeated-corruption README undercounts following on synthetic sets** (item-level foil vs hop-specific foil; see E4). It also predates the growth of `adam_heldout_h58`: Inkling now has about 1,035 rows per arm, and 104–110 Qwen3-32B rows exist although the README says Qwen was not run on frozen k=5–8. It needs a re-run with a hop-specific decoy.
3. **Context-swap leak filter.** It needs the CoT text in `.runs/e4_scale_<m>/`, which is not in git, so the filtered counts cannot be regenerated from the repo. Three files are stale:
   - `CTX_SWAP_raw.txt` (30B-A3B block shows 92/92)
   - hub note `2012-context-pointer-swap.md` (30B-A3B leak cell 22/25; it is now 45/54)
   - `faithfulness/FAITHFULNESS.md` (92/92 and "every written step stays true")

   The audit's report of 1–19 continue-arm prefixes per model containing a foil-only entity is **UNVERIFIED** here.
4. **Facts hidden: gold stays at 45–61%,** well above the 25% guessing rate, in both the edited and the control arm. One possibility is that the model's own prefix, written with facts visible, restates the last-hop fact; this was not checked. The D2 claim rests only on foil rates matching the control.
5. **Quoted vs own placement** is confounded with position in the trace. The first quoted and first own mention of an entity are at different offsets.
6. **MuSiQue has no foil.** "Foil 0%" there is by construction; only gold retention is informative. Qwen is at ceiling without CoT.
7. **Closed-book TwoHopFact.** The mapping from the injected bridge entity to the foil option is **UNVERIFIED** (`foil_path=None`). Inkling's non-terminating reasoning (median 9,095 words in unparsed 16k traces) is unexplained.
8. **"Silent" has two definitions.** The faithfulness leaderboard reports silent recovery 0 for Inkling: answer gold with the true intermediate never rewritten (`classify_outcome`). The relabel pass reports 12.9% pooled (22.1% on `hard`): answer gold with no error marker. The two numbers are not in conflict, but must not be quoted interchangeably.
9. **Branch-only sources.** `coherentchain/FINDINGS.md`, the current coherentchain CSVs and figure, `relabel/`, and the superseded-notice header of `dynamics/FINDINGS.md` are only on `origin/claude/charming-brahmagupta-z40xxc`. Main holds older coherentchain CSVs.
10. **Provenance gaps.** Providers for gpt-oss-120b, gpt-oss-20b and deepseek-r1-0528 are not recorded in their shards. The e4 README still quotes stale figures ("consistent false chain followed 24% (14B)"; matched true control "0/287"). The hub note `2007-facts-hidden.md` describes the 14B run as partial (n≈57); `findings.csv` now has n=173.
11. **Single seed, temperature 0, text route only.** None of D–F has an exact-replay counterpart. Wilson intervals on multi-row cells ignore clustering within items.
