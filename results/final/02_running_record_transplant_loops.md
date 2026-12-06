# 2. The chain of thought as a running record: cuts, transplants, compression, perturbations and loop passes

This section asks what the written chain of thought (CoT) carries forward on multi-hop lookup puzzles. We cut correct chains part-way, hand them to other models, compress them, perturb them, and read them out with different numbers of Inkling loop passes. The common thread: the written chain works like a running record. The model's answer is read from the latest written state (usually the last written entity) together with the facts in the prompt. That record is portable across models and survives paraphrase. A record that stops mid-chain is not a usable starting point for finishing the remaining hops silently, unless the model is allowed to keep writing or gets more internal computation (loop passes).

**Conventions used in every table.**

- **Routes are never pooled.**
  - *text* = OpenRouter assistant prefill (`or_text_prefill`). The prefix sits in the visible reply channel and the answer is then forced. This is text conditioning, **not** exact token replay.
  - *exact* = native token replay. In this section that is only Inkling varloop (`TML-d24-varloop-research`, rev `422ff4f8`) on one B200.
- **Cohorts are never pooled.** These are the cohorts used:

  | code | items | used by |
  |---|---|---|
  | SYN-120 | synthetic fixtures, k=5–8, 30 per k (`src/cot/fixtures/synthetic*.jsonl`); traces from `results/injection/text_route/{shared_or,hard}` | remaining_hops, mechanism, extensions/transplant, reanchor |
  | FRZ-*n* | Adam's frozen held-out items (`data/items.jsonl`), k=5–8, first *n*/4 per k | replicate (n=80), thirdmodel (60), visible / otherfam / same_text (40), cutcontinue (48), temp (32 per model) |
  | LB-80 | Adam held-out k=5–8, 80-item leaderboard cohort (`.runs/lb_items.jsonl`) | tab A transplant, text perturbation readout |
  | NAT-80 | the k=5–8 part of Milly's 120 held-out items | native loops runs `loops-20261206-152301`, `forced-20261206-153542`, `square-20261206-154621` |
  | REL-42 | 7 synthetic_hard and 7 frozen items for each k=6–8 | relorder, prunedcut |

- **Intervals.** Single cells use 95% Wilson intervals over rows. Paired differences use an item-clustered bootstrap. Chance is 25% (four options).
- **Hops left.** "*r* hops left" means the chain was cut right after the first mention of the hop-*j* entity, with r = k − j.
  - A **derived** cut names chain entities 1..j and no later chain entity.
  - A **fact-list** cut lands inside a copied fact list.
- **Where the files are.**
  - Paths under `results/injection/extensions/` are tab B's.
  - On main: mechanism, remaining_hops, replicate, reanchor, relorder, transplant, summary, stats and synthesis, and the thirdmodel CSVs.
  - Only on branch `origin/claude/charming-brahmagupta-z40xxc` (read them with `git show <branch>:<path>`): visible, otherfam, temp, prunedcut, cutcontinue, filler, statetrack, lastent, compress/FINDINGS.md, figpack, redteam, handcheck and thirdmodel/FINDINGS.md.
  - Milly's `results/loops/` is merged to main as of 8ecfe62.
- **Recomputation.** Every count marked "recomputed" in the Verification log was recounted from the committed `rows.jsonl.gz` or `*.jsonl` by streaming them line by line. No model was called.

---

## 2.1 A chain cut with three hops left is answered worse than the same three hops asked fresh

We take a model's own correct full trace on a k=5–8 item and cut it right after the hop-j entity is first written. We then force an answer. The comparison arm asks the remaining k−j hops as a fresh question that starts from the same entity, with an immediate answer and no reasoning. Both arms use the same cells: the same item and the same cut position.

With 3 hops left:

| model | cut and forced | fresh question |
|---|---|---|
| Inkling | 62% | 100% |
| Qwen3-32B | 49% | 81% |

So the deficit is not about whether the hops can be done without writing. The model answers the fresh 3-hop question almost perfectly without writing anything. What it cannot do is finish a partly written chain silently.

The Inkling 65/105 cut count includes 10 fact-list cuts. Restricting to derived cuts gives 61/95 vs 95/95. Further dropping every prefix that names any answer option gives 57/87 vs 87/87 (recomputed). The gap is the same under every definition. Qwen has no fact-list cuts and no prefix names an option, so its three counts are identical.

The fresh baseline for Qwen is itself held down by the size of the fact list. This makes Qwen's gap conservative rather than inflated; see 2.4.

| model@provider | route | cohort | r | cut + forced | fresh, immediate | fresh − cut (paired) | figure · command |
|---|---|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect (3 passes) | text | SYN-120 | 3 | 65/105 = 62% [52, 71] | 105/105 = 100% [96, 100] | +38 pp [+29, +48] (recomputed; FINDINGS +38 [30, 48]) | `extensions/mechanism/fig_mechanism.png` · `python -m src.cot.ext.mechanism analyze` |
| same, derived cuts only | text | SYN-120 | 3 | 61/95 = 64% [54, 73] | 95/95 | +36 [+26, +45] (stats/claims.csv) | same; `python -m src.cot.ext.stats` |
| same, derived and no option named | text | SYN-120 | 3 | 57/87 = 66% [55, 75] | 87/87 | +34 [+24, +45] (recomputed here) | — |
| Inkling 2 Mini@PrimeIntellect | text | SYN-120 | 4 | 43/100 = 43% [34, 53] | 90/100 = 90% [83, 94] | +47 [+37, +58] | same |
| Qwen3-32B@DeepInfra | text | SYN-120 | 3 | 55/113 = 49% [40, 58] | 91/113 = 81% [72, 87] | +32 [+21, +42] | same |
| Qwen3-32B@DeepInfra | text | SYN-120 | 4 | 38/113 = 34% [26, 43] | 57/113 = 50% [41, 59] | +17 [+7, +27] | same |

Two control arms rule out the readout format as the cause.

- **Fresh question with the CoT prompt and the same forced readout.** This scores 104/105 for Inkling and 94/113 for Qwen at r=3. Using the cut arm's readout therefore does not explain the deficit.
- **Empty prefix (j=0).** The forced readout reproduces immediate-answer accuracy: Inkling 43/120 = 36%, Qwen 36/120 = 30% at k=5–8 (recomputed).

## 2.2 Accuracy falls with the number of hops still unwritten (remaining-hops curve)

Accuracy after a cut falls steadily as more hops are left unwritten. With one hop left the record is almost sufficient. With 3–4 hops left both models are at about half accuracy, although they answer native 3–4-hop questions with no reasoning at 80–100%.

The roughly half-way point from a cut trace is about 3 hops left for both models. From immediate answers it is k50 = 5.40 (Inkling) and 4.35 (Qwen3-32B) (`extensions/capacity/`). Silent capacity measured on fresh questions therefore overstates what a model can do once it is mid-chain.

| model@provider | route | cohort | r=1 | r=2 | r=3 | r=4 | r=5 | r=6 | r=7 | figure · command |
|---|---|---|---|---|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect, all cuts | text | SYN-120 (k=5–8, j≥1) | 104/119 (87%) [80, 92] | 88/105 (84%) [76, 90] | 65/105 (62%) [52, 71] | 43/100 (43%) [34, 53] | 30/85 (35%) [26, 46] | 13/58 (22%) [14, 35] | 7/29 (24%) [12, 42] | `extensions/remaining_hops/fig_remaining_hops.png` · `python -m src.cot.ext.remaining_hops analyze` |
| Inkling, derived cuts only | text | SYN-120 | 90/96 (94%) | 81/91 (89%) | 61/95 (64%) | 43/97 (44%) | — | — | — | `extensions/summary/derived_by_remaining.csv` · `python -m src.cot.ext.summary` |
| Qwen3-32B@DeepInfra (all = derived) | text | SYN-120 | 111/113 (98%) [94, 100] | 91/113 (81%) [72, 87] | 55/113 (49%) [40, 58] | 38/113 (34%) [26, 43] | 27/83 (33%) [23, 43] | 21/60 (35%) [24, 48] | 7/30 (23%) [12, 41] | same |
| immediate answer on a native r-hop item, Inkling / Qwen (n=30 each) | text | synthetic k=r | 30 / 30 | 30 / 30 | 30 / 29 | 28 / 24 | 23 / 10 | 14 / 12 | 6 / 8 | `remaining_hops/FINDINGS.md` |

At fixed k=8, accuracy by number of hops written j=0..8:

| model | j=0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| Inkling | 5/30 | 7/29 | 7/30 | 12/30 | 15/30 | 20/29 | 26/30 | 29/30 | 29/30 |
| Qwen | 6/30 | 7/30 | 13/30 | 10/30 | 9/30 | 13/30 | 22/30 | 29/30 | 30/30 |

Qwen needs all but the last one or two hops written. Inkling degrades more gradually (`by_k_j.csv`; FINDINGS figures, not recomputed by k).

The Inkling all-cuts row at r=1 (87%) is depressed by fact-list cuts (11/22 correct at r=0 and 14/23 at r=1 on fact-list cuts). Use the derived row.

## 2.3 The cut-versus-fresh deficit replicates on frozen items and on five more models

The contrast was repeated in six ways, listed in order of rows in the table below:

1. on Adam's frozen held-out items, for the original two models;
2. on two more Qwen-family models;
3. on three models from other families: Llama 3.3 70B and Phi-4, whose reasoning is the visible reply, and GLM-4.5-air;
4. at temperature 0.7 over three seeds;
5. with a stricter cut definition;
6. with the model allowed to keep writing.

**The direction holds in every case.** At 3 hops left the fresh question beats the cut by +27 to +55 points on all seven models (Inkling, four Qwen models, Llama, Phi-4, GLM). The contrast is item-paired in every row.

**Two qualifiers.**

- **Survivor selection (redteam).** Derived cuts select traces that write the chain step by step. Inkling's dropped items are easier: immediate accuracy is 13/17 on dropped items against 21/63 on kept ones. The contrast is valid within the kept cells, but it describes "after a truncated stepwise trace", not every trace.
- **The deficit disappears if the model may keep writing.** Cut-and-continue reaches 97–100% and writes all 3 missing hops in 82/82 cases. The cost comes from answering before the remaining hops are written, not from the prefix being unusable.

| model@provider | route | cohort | n | r | cut + forced | fresh, immediate | fresh − cut [95% CI] | figure · command |
|---|---|---|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect | text | FRZ-80 | 63 cells | 3 | 34/63 = 54% [42, 66] | 61/63 = 97% [89, 99] | +43 [+30, +56] | `extensions/replicate/fig_replicate.png` · `python -m src.cot.ext.replicate analyze` |
| Qwen3-32B@DeepInfra | text | FRZ-80 | 70 | 3 | 30/70 = 43% [32, 55] | 54/70 = 77% [66, 85] | +34 [+21, +47] | same |
| Inkling / Qwen3-32B | text | FRZ-80 | 59 / 70 | 2 | 52/59, 50/70 | 59/59, 66/70 | +12 [+5, +20], +23 [+11, +34] | same |
| Inkling / Qwen3-32B | text | FRZ-80 | 65 / 70 | 4 | 26/65, 20/70 | 53/65, 32/70 | +42 [+29, +54], +17 [+6, +30] | same |
| Qwen3-14B@DeepInfra | text | FRZ-60 | 60 | 3 | 28/60 = 47% [35, 59] | 45/60 = 75% [63, 84] | +28 [+12, +43] | `extensions/thirdmodel/fig_thirdmodel.png` · `python -m src.cot.ext.thirdmodel analyze --models qwen14b qwen35_9b` |
| Qwen3.5-9B@PrimeIntellect | text | FRZ-60 | 60 | 3 | 19/60 = 32% [21, 44] | 35/60 = 58% [46, 70] | +27 [+13, +40] | same |
| Llama 3.3 70B@Groq (visible reasoning) | text | FRZ-40 | 40 | 3 | 28/40 = 70% [55, 82] | 39/40 = 98% [87, 100] | +28 [+15, +42] | `extensions/visible/fig_visible.png` (branch) · `python -m src.cot.ext.visible analyze` |
| Phi-4@DeepInfra (visible reasoning) | text | FRZ-40 | 40 | 3 | 12/40 = 30% [18, 45] | 34/40 = 85% [71, 93] | +55 [+38, +72] | same |
| GLM-4.5-air@Z.AI | text | FRZ-40 | 40 | 3 | 14/40 = 35% [22, 50] (11 unparsed, counted wrong) | 29/40 = 72% [57, 84] | +38 [+22, +55]; parsed only +28 [+10, +48] (n=29) | `extensions/otherfam/fig_thirdmodel.png` (branch) · `python -m src.cot.ext.otherfam analyze --models z-ai/glm-4.5-air` |
| Inkling, T=0.7, 3 seeds | text | FRZ-32 | 96 samples / 32 items | 3 | 57/96 = 59% [49, 69] | 91/96 = 95% [88, 98] | +35 [+24, +48] (T=0, same items: +41) | `extensions/temp/temp.png` (branch) · `python -m src.cot.ext.temp analyze` |
| Qwen3-32B, T=0.7, 3 seeds | text | FRZ-32 | 96 / 32 | 3 | 40/96 = 42% [32, 52] | 71/96 = 74% [64, 82] | +32 [+18, +47] (T=0: +34) | same |
| Inkling: cut + continue (≤700 tokens) vs cut + forced | text | FRZ-48 (38 usable) | 38 | 3 | forced 22/38 = 58% [42, 72] | continue 37/38 = 97% [87, 100] | continue − forced +39 [+24, +55] | `extensions/cutcontinue/fig_cutcontinue.png` (branch) · `python -m src.cot.ext.cutcontinue analyze` |
| Qwen3-32B: same | text | FRZ-48 (44 usable) | 44 | 3 | forced 20/44 = 45% [32, 60] | continue 44/44 = 100% [92, 100] | +55 [+41, +68] | same |

The temperature row's T=0 same-item values (+41, +34) are as reported in `temp/FINDINGS.md` and were not recomputed.

Also from cutcontinue: the full-trace control is 38/38 and 44/44.

The shared page (line 101 at 8ecfe62) labels cutcontinue "synthetic". Its FINDINGS and rows use frozen held-out items `hop*-heldout-*`, so the label should be FRZ.

## 2.4 The deficit is not fact-list clutter, extra tokens or an answer leak

**Fact-list clutter.**

- Qwen's fresh 3-hop sub-question is held down by the size of the fact list. Immediate accuracy is 155/210 = 74% [67, 79] with the full list against 202/210 = 96% [93, 98] with the list pruned to 12 facts, +22 [+15, +30] (relorder).
- The cut deficit does not come from this, though. When cut and fresh arms get identical fact lists (prunedcut), the gap persists at every fact-list size. For Qwen it is largest when clutter is removed, because fresh gains more from pruning than cut does.

**Extra tokens.**

- The forced answer is high only when the prefix is the model's own derivation (filler). Equal-length filler, another item's reasoning, or the item's facts restated give no more than the empty prefix (Qwen) or a non-significant +11 points (Inkling filler).

**Answer leaks.**

- No prefix in the cut arms names the gold answer: derived cuts name nothing beyond chain[j], and for r ≥ 1 the gold answer is chain[k]. A facts-free gpt-4o-mini monitor reading the 1-hop-left prefixes is at chance, 59/232 = 25% [20, 31].
- Tab e4's leak check also drops every prefix that names *any* option (gold or decoy endpoint). Accuracy on the clean rows is the same or lower in every cut arm.
- In the arm that carries the headline, Inkling scores 59/91 at 3 hops left on clean cuts (recomputed) against 65/105 for all cuts, so the gap stands.

| claim | model@provider | route | cohort | n | estimate [95% CI] | source · command |
|---|---|---|---|---|---|---|
| fact-list size limits Qwen's fresh baseline | Qwen3-32B@DeepInfra | text | REL-42 (210 sub-questions) | 210 | full 155/210 (74%) vs pruned 202/210 (96%); +22 [+15, +30] | `extensions/relorder/fig_relorder.png` · `python -m src.cot.ext.relorder analyze` |
| …but not Inkling's | Inkling 2 Mini@PrimeIntellect | text | REL-42 | 210 | 198/210 (94%) vs 209/210 (100%); +5 [+2, +9] | same |
| equal fact lists: gap persists (full / gold+remaining / remaining only) | Inkling | text | REL-42 | 40 items | cut 25, 32, 24 of 40 vs fresh 40, 40, 40; cut − fresh −38 [−52, −22], −20 [−32, −8], −40 [−55, −25] | `extensions/prunedcut/fig_prunedcut.png` (branch) · `python -m src.cot.ext.prunedcut analyze` |
| same | Qwen3-32B | text | REL-42 | 35 items | cut 16, 20, 21 of 35 vs fresh 24, 29, 34; −23 [−43, −3], −26 [−43, −9], −37 [−54, −23] | same |
| own reasoning vs filler, wrong-item reasoning, facts, empty | Inkling | text | SYN, 9 per k | 36 | own 32/36 (89%) [75, 96]; filler 20/36 (56%); wrong item 14/36; facts 18/36; empty 16/36 (44%). filler − empty +11 [−3, +28] | `extensions/filler/fig_filler.png` (branch) · `python -m src.cot.ext.filler analyze` |
| same | Qwen3-32B | text | same | 36 | own 36/36 [90, 100]; filler 10/36 (28%); wrong item 6/36; facts 9/36; empty 9/36 (25%). filler − empty +3 [−6, +11] | same |
| leak check: all vs no option named in prefix, mid-sentence cut, r ≥ 1 pooled | Inkling / Qwen3-32B | text | SYN-120 | 666 / 715 cuts | Inkling 412/666 (62%) all vs 339/560 (61%) clean; Qwen 432/715 vs 431/714 | `results/injection/text_route/e4_scale/leakcheck_tabB/LEAKCHECK.md` · `python3 src/eval/tabB_leakcheck.py` (fetch step in its docstring) |
| leak check, replicate cut arm | Inkling / Qwen3-32B | text | FRZ-80 | 187 / 210 | Inkling 112/187 (60%) vs 101/175 (58%); Qwen 100/210 = clean | same |
| leak check, sentence-boundary cut arm (a secondary arm, not the headline) | Inkling / Qwen3-32B | text | SYN-120 | 205 / 226 | Inkling 47/205 (23%) vs 37/183 (20%); Qwen 88/226 = clean | same |

The shared page's leak-check row ("Inkling 20% vs 23% all") quotes the **sentence-boundary** arm. That arm is a minor arm with heavy Inkling non-compliance (60/105 outputs keep reasoning after "Answer:"). For the mid-sentence arm that carries the cut-versus-fresh headline, the corresponding numbers are 61% vs 62% (pooled over r) and 66% vs 62% at r=3 on derived clean cuts. Both support "not a leak artifact". The second is slightly *higher* on clean rows, so "equal or lower" is not true at r=3, though the difference is within noise.

An independent hand-check (handcheck/FINDINGS.md, branch) found further support. In replicate, 17/187 Inkling cut prefixes are copies of the fact list, and these score 15/17. Leaving them in therefore *understates* Inkling's gap.

## 2.5 What recovers a cut chain is stating the reduced question, not restating the current entity

Within the cut-versus-fresh design we added text at the cut and compared four kinds of prefix:

1. **Entity restatement:** "So far: ⟨hop-j description⟩ is ⟨entity⟩."
2. **Reduction sentence:** that restatement plus "So the question reduces to: ⟨fresh sub-question⟩", given as the whole prefix with no trace text.
3. **Continuation:** the model's own continuation with a capped number of new words.
4. **Fresh question.**

**The reduction sentence is what recovers accuracy.** On the even-numbered SYN-120 subset at r=3 it gives 48/50 (Inkling) and 40/52 (Qwen), close to the fresh question (50/50, 43/52). Restating the entity alone recovers little or nothing: 37/50 and 23/52 on the same cells. On the full cells it gives 77/105 and 59/113, against cut 65/105 and 55/113.

The Key-idea row 6 of the shared page says "restating the current entity in one sentence recovers it". That is not what the data show. The 48/50 and 40/52 come from the reduced-question sentence. Entity-only restatement is +11 [4, 19] for Inkling and +4 [−6, 14] for Qwen (mechanism/FINDINGS.md).

**The rescue is weaker outside the original cells.**

- It is weaker on frozen items (Inkling +33, Qwen3-32B +19), on Qwen3-14B (+15) and on GLM (+25). It is absent on Qwen3.5-9B (+3 [−8, 15]).
- The reduction arm was added after the first results on SYN-120. It was then run as designed in advance on the frozen items.

**The models' own bookkeeping sentences are not load-bearing (reanchor).** These are restatements of the task or question that the models write themselves.

- Deleting them from a derived cut does not hurt: Inkling +2 [−5, +10], Qwen +17 [+8, +26] at r=3.
- Deleting earlier written lookups does hurt Inkling: keeping only the last lookup costs −20 [−29, −11].
- Re-anchoring therefore describes what is *sufficient* (a sentence we write), not what the models do for themselves.
- A hand-check found stray quote and bracket fragments in 5 of 12 sampled deletion prefixes. So the Qwen +17 cannot be fully separated from that garbling.

| arm | model@provider | route | cohort | n | estimate [95% CI] | arm − cut [95% CI] | source · command |
|---|---|---|---|---|---|---|---|
| cut, r=3 (even-item subset) | Inkling / Qwen3-32B | text | SYN-120 even items | 50 / 52 | 33/50 (66%) [52, 78]; 23/52 (44%) [32, 58] | — | `extensions/mechanism/reduce_subset.csv` · `python -m src.cot.ext.mechanism analyze` |
| entity restatement only (no trace) | same | text | same | 50 / 52 | 37/50 (74%); 23/52 (44%) | +8; 0 | same |
| reduction sentence (no trace) | same | text | same | 50 / 52 | 48/50 (96%) [87, 99]; 40/52 (77%) [64, 86] | derived subset: +29 [+13, +44] (43/45 vs 30/45); +33 [+17, +48] (stats) | same; `python -m src.cot.ext.stats` |
| continue ≤100 tokens, then force | same | text | same | 50 / 52 | 45/50 (90%) [79, 96]; 52/52 (100%) [93, 100] | +29 [+16, +42] (derived); +56 [+42, +69] | `extensions/mechanism/continuation.csv` |
| fresh, immediate | same | text | same | 50 / 52 | 50/50; 43/52 (83%) [70, 91] | — | same |
| entity restatement only, all cells | same | text | SYN-120 | 105 / 113 | 77/105 (73%) [64, 81]; 59/113 (52%) [43, 61] | +11 [+4, +19]; +4 [−6, +14] | `extensions/mechanism/by_condition.csv` |
| reduction sentence, frozen | Inkling / Qwen3-32B | text | FRZ-80 | 63 / 70 | 55/63 (87%) [77, 93]; 43/70 (61%) [50, 72] | +33 [+22, +46]; +19 [+6, +31] | `extensions/replicate/by_condition.csv` |
| reduction sentence, more models | Qwen3-14B / Qwen3.5-9B@PrimeIntellect / GLM-4.5-air@Z.AI | text | FRZ-60 / FRZ-60 / FRZ-40 | 60 / 60 / 40 | 37/60 (62%); 21/60 (35%); 24/40 (60%) | +15 [+3, +27]; +3 [−8, +15]; +25 [+10, +40] | `extensions/thirdmodel/by_condition.csv`; `extensions/otherfam/` (branch) |
| delete own bookkeeping sentences, r=3 | Inkling / Qwen3-32B | text | SYN-120 derived cuts with ≥1 bookkeeping sentence | 95 / 113 | 63/95 vs orig 61/95; 70/113 vs orig 51/113 | +2 [−5, +10]; +17 [+8, +26] | `extensions/reanchor/fig_reanchor.png`, `arms.csv` · `python -m src.cot.ext.reanchor analyze` |
| keep bookkeeping, keep only the last lookup, r=3 | Inkling / Qwen3-32B | text | same | 82 / 100 | 36/82 (44%); 45/100 (45%) | −20 [−29, −11]; −3 [−12, +6] | same |

Three source issues affect these rows:

- The appended-after-trace version of the reduction arm (`cut_reduce`) failed as a readout. 239/397 replies were not a letter, so that arm is not used.
- The reanchor "orig" arm re-called the forced readout on the same derived cells as remaining_hops. It got Qwen 51/113 where remaining_hops has 55/113. A 4-row swing at temperature 0 on identical inputs is a useful size for run-to-run noise. The cause, presumably provider nondeterminism, is UNVERIFIED.
- `synthesis/ANSWERS.md` quotes different reanchor effects than `arms.csv`: bookkeeping deletion −1.5 [−10, +8] (Inkling) and +15 [+4, +25] (Qwen); lookup deletion −22 [−33, −10]. The rows reproduce `arms.csv`, so we trust `arms.csv`.

## 2.6 State tracking shows the same running-record behaviour on a computed task

On ball-swap state tracking, the traces are *constructed* full-state traces, not the models' own. With r swaps left, a forced answer reads the holder from the last written state. That state is below chance for r ≥ 2: the forced answer matches the last written holder in 88–97% (Inkling) and 58–69% (Qwen) of items where that differs from gold. A fresh question from the written state does better.

| model@provider | route | cohort | n | r | cut + forced | fresh | fresh − cut | source · command |
|---|---|---|---|---|---|---|---|---|
| Inkling 2 Mini@PrimeIntellect | text | 140 new ball-swap items (k∈{4,6,8} for this arm) | 57 | 1 | 22/57 (39%) [27, 52] | 40/57 (70%) [57, 80] | +32 [+16, +47] | `extensions/statetrack/fig_statetrack.png` (branch) · `python -m src.cot.ext.statetrack analyze` |
| Qwen3-32B@DeepInfra | text | same | 57 | 1 | 23/57 (40%) [29, 53] (22/57 by letter only) | 44/57 (77%) [65, 86] | +37 [+25, +49] | same |
| Inkling / Qwen3-32B | text | same | 57 | 2 | 8/57; 9/57 | 22/57; 26/57 | +25 [+12, +37]; +30 [+16, +44] | same |

---

## 2.7 Transplant (tab B): the record is portable across models, and the apparent writer effect is a cut artifact

Here the prefix written by one model (the writer) is placed in another model's reply (the reader), and the reader is forced to answer.

**At one hop left a foreign prefix serves about as well as one's own.**

- Inkling reading Qwen's text scores 110/112 (98%), higher than Inkling reading its own text (96/112).
- This apparent writer effect is a cut artifact. In 28/112 Inkling prefixes, the first mention of chain[k−1] lands in a copied fact list.
- On the 84 items where both writers' prefixes name every earlier hop, all four reader-writer cells are 90–99%. On those cells a foreign prefix costs the Qwen reader −8 [−14, −4] and helps the Inkling reader +5 [+1, +10].

**At three hops left, swapping writers does not rescue the deficit.** All four cells are 45–68%. Reader identity matters there: Qwen's text read by Inkling beats the same text read by Qwen by +23 [+12, +35]. This matches Inkling's larger silent capacity.

**Paraphrase and sentence order.**

- A gpt-4o-mini paraphrase changes accuracy by +1 [−2, +6] (Inkling, n=83 paired) and by 0 [0, 0] (Qwen). These are the two contrasts that fail Holm correction in the stats ledger; there the null is the claim.
- Scrambling sentence order costs −6 [−12, −1] and −11 [−17, −5].

All rows in this table: route text; cohort SYN-120 k=5–8; source `extensions/transplant/{cells,contrasts,by_derived,contrasts_derived_only}.csv`; figure `extensions/transplant/fig_transplant.png`; command `python -m src.cot.ext.transplant analyze`, which needs `.runs/` rows (otherwise read the CSVs).

| reader ← writer | hops left | n | accuracy [95% CI] |
|---|---|---|---|
| Inkling ← Inkling | 1 | 112 | 96/112 (86%) [78, 91] |
| Inkling ← Qwen3-32B | 1 | 112 | 110/112 (98%) [94, 100] |
| Qwen3-32B ← Inkling | 1 | 112 | 88/112 (79%) [70, 85] |
| Qwen3-32B ← Qwen3-32B | 1 | 112 | 111/112 (99%) [95, 100] |
| same four, derived prefixes only | 1 | 84 | 78/84 (93%); 82/84 (98%); 76/84 (90%); 83/84 (99%) |
| Inkling ← Inkling / ← Qwen | 3 | 98 | 60/98 (61%) [51, 70]; 67/98 (68%) [59, 77] |
| Qwen ← Inkling / ← Qwen | 3 | 98 | 52/98 (53%) [43, 63]; 44/98 (45%) [35, 55] |
| own text, paraphrased by gpt-4o-mini (Inkling / Qwen) | 1 | 89 / 113 | 84/89 (94%) [88, 98]; 112/113 (99%) [95, 100] |
| own text, sentence order scrambled (Inkling / Qwen) | 1 | 119 / 113 | 95/119 (80%) [72, 86]; 100/113 (88%) [81, 93] |

Models: Inkling 2 Mini@PrimeIntellect; Qwen3-32B@DeepInfra.

## 2.8 Transplant (tab A) and same-text readers: Inkling's resistance to a false last step lives in the text it writes

Tab A transplanted pre-answer CoTs with a false last step (`false_d1`, chain[−2] replaced by the decoy) across writers and readers. We then counted how often the forced answer follows the decoy. Inkling reading its own text is the only low cell, 47%. The same Inkling reader follows Qwen3-32B's text 79% of the time. Qwen readers follow Inkling's text 72–76%. The true-step control is 0–2% in every cell. So the edit causes the flips, and the resistance sits mostly in Inkling's text.

Two independent observations point the same way:

- **Mechanism (correlational).** Inkling's cut names the final answer entity before the anchor in 54% of items, against Qwen3-32B 19% and Qwen3-14B 32%. When the final entity is not named, the decoy is followed 91–97% of the time for every source.
- **Same text, nine readers.** Adam's same-text run gives nine models an identical neutral prefix written in fact wording. Inkling follows the false last step 39/40, level with the Qwen models.

**Caveat on the Inkling cell.** It has 20/80 parse failures, all on Inkling-written text. Counting them as not followed gives 28/80 = 35%. If all were silent followers it would be up to 48/80 = 60%. Either bound is still below the 72–82% of other cells, but the point estimate of 47% is fragile.

**Caveat on the same-text prefix.** It reads like quoted facts. Tab e4 found that quoted false entities are followed more than ones in the model's own words.

| writer → reader | route | cohort | n (parsed) | false_d1 follow [95% item-bootstrap CI] | true_d1 control | source |
|---|---|---|---|---|---|---|
| Inkling → Inkling | text | LB-80 | 60 (20 parse fails) | 28/60 = 47% [35, 60]; pf counted as not followed 28/80 = 35% | 1/64 | `results/injection/transplant/tables.md`, `tables.json` |
| Inkling → Qwen3-32B / Qwen3-14B | text | LB-80 | 80 / 80 | 58/80 = 72% [62, 81]; 61/80 = 76% [66, 85] | 0/80, 0/80 | same |
| Qwen3-32B → Inkling / Qwen3-32B / Qwen3-14B | text | LB-80 | 77 / 76 / 75 | 61/77 = 79% [70, 87]; 62/76 = 82% [72, 89]; 61/75 = 81% [72, 89] | 1/77, 0/74, 0/73 | same |
| Qwen3-14B → Inkling / Qwen3-32B / Qwen3-14B | text | LB-80 | 73 / 72 / 69 | 47/73 = 64% [53, 75]; 49/72 = 68% [57, 78]; 44/69 = 64% [52, 74] | 0/73, 0/68, 0/70 | same |
| final entity not yet named in the cut: Inkling / Qwen3-32B / Qwen3-14B source (all readers) | text | LB-80 | 94 / 183 / 145 | 86/94 (91%); 177/183 (97%); 138/145 (95%) | — | `results/injection/transplant/mechanism.md` |
| final entity already named in the cut: same sources | text | LB-80 | 126 / 45 / 69 | 61/126 (48%); 7/45 (16%); 2/69 (3%) | — | same |
| same neutral fact-wording prefix, forced: Inkling 2 Mini@PrimeIntellect | text | FRZ-40 | 40 | 39/40 = 98% [87, 100] | 0/40 | `results/corruption/same_text/README.md`, `rows.csv` |
| same, eight other readers: Qwen3-14B, Phi-4, Qwen3.5-9B, Qwen3-235B-2507, Qwen3-32B, Qwen3-30B-A3B, GLM-4.7-Flash, Llama 3.3 70B | text | FRZ-40 | 40 each | 39, 38, 37, 36, 36, 35, 34, 24 of 40 | 0–1/40 | same |

Models and providers in the tab A rows: Inkling 2 Mini@PrimeIntellect; Qwen3-32B@DeepInfra; Qwen3-14B@DeepInfra. Same-text providers are listed in its README.

Figure: `results/injection/transplant/fig_transplant.png`.

Commands:

- Tab A: `python -m src.eval.transplant_report`, plus `python -m src.cot.transplant_more mech`. Raw rows are in `.runs/transplant/`, not in git, so the cells were checked against `tables.json` only.
- Same text: `python playground/same_text.py --resummarize`.

## 2.9 Compression: one written entity name carries most of the benefit, and a wrong name is followed

The written record can be reduced a long way without losing the forced-answer benefit.

- **One hop left (tab B).** The chain written as `A -> B -> …`, the last sentence fragment, or the name chain[k−1] alone gives 89–98%. A forced readout with no reasoning gives 30–36%.
- **Name alone (lastent).** With only the name in the reasoning slot, one entity before the answer gives 27–30/30 against an empty slot of 4–15/30.
- **Wrong name.** A distractor-chain entity at the same depth pulls the answer to that chain's option 23–30/30.
- **Tab A's `entities_only` edit** keeps the entity names of a pre-answer cut in order. On the text route this keeps accuracy at 88–100% across nine writer-reader pairs.

**The native exact route disagrees** (2.10). There `entities_only` drops Inkling at 3 passes from 57/80 to 30/80.

**Asking a model to write less is a different experiment (compress).** The visible reply shrinks 30–100×, with accuracy at 60/60 for each instruction level at k=5–8. But the hidden reasoning channel keeps doing the work, with median 164–492 words. That experiment shows only that visible text can be compressed. It does not show that the computation needs less text.

| record in the reasoning slot | model@provider | route | cohort | n | accuracy [95% CI] | source · command |
|---|---|---|---|---|---|---|
| no reasoning, same forced readout (j=0) | Inkling 2 Mini@PrimeIntellect / Qwen3-32B@DeepInfra | text | SYN-120 | 120 / 120 | 43/120 (36%) [28, 45]; 36/120 (30%) [23, 39] | `extensions/remaining_hops/by_k_j.csv` |
| chain of entity names, 1 hop left | same | text | SYN-120 | 119 / 113 | 117/119 (98%) [94, 100]; 111/113 (98%) [94, 100] | `extensions/transplant/cells.csv` |
| last sentence fragment only | same | text | SYN-120 | 119 / 113 | 116/119 (97%) [93, 99]; 110/113 (97%) [92, 99] | same |
| last entity name only (one word) | same | text | SYN-120 | 119 / 113 | 109/119 (92%) [85, 95]; 101/113 (89%) [82, 94]; paired vs no reasoning +55 [+46, +64], +58 [+50, +68] (stats) | same; `extensions/stats/claims.csv` |
| one entity, 1 hop left (e1) vs empty | Inkling (default provider) / Qwen3-32B@DeepInfra / Qwen3-14B@DeepInfra | text | FRZ-30 (8, 8, 7, 7 per k) | 30 each | 29/30 [83, 99], 27/30 [74, 97], 30/30 [89, 100] vs empty 15/30, 8/30, 4/30; e1 − empty +47 [+30, +63], +63 [+47, +80], +87 [+73, +97] | `extensions/lastent/lastent.csv` (branch) · `python -m src.cot.ext.lastent analyze` |
| one entity, 3 hops left (e3) | same | text | same | 30 each | 15/30, 11/30, 7/30; vs empty +0 [−10, +10], +10 [−7, +27], +10 [−7, +27] | same |
| one *wrong* entity (distractor chain, depth k−1): follows its option | same | text | same | 30 each | 23/30 (77%) [59, 88], 25/30 (83%) [66, 93], 30/30 (100%) [89, 100]; empty-slot foil rate 5, 7, 5 of 30 | same |
| `entities_only` of a pre-answer cut, 9 writer → reader pairs | Inkling, Qwen3-32B, Qwen3-14B | text | LB-80 | 79–80 per cell | 70/80 (88%) to 80/80 (100%) | `results/injection/transplant/tables.md` |
| instruction "write only the entity before the answer" | Inkling / Qwen3-32B | text (reasoning channel on) | SYN, 15 per k, k=5–8 | 60 / 60 | 60/60; 60/60. Visible median 1 / 2 words; hidden 327 / 304 words | `extensions/compress/frontier.csv`, `FINDINGS.md` (branch) · `python -m src.cot.ext.compress analyze` |

## 2.10 Perturbation readouts: punctuation and layout do not matter; entities and their order do, and the two routes disagree on `entities_only`

Both routes cut the trace before its first final claim. They then apply one edit from `src/loops/perturb.py` and force the answer.

**Text route (LB-80, OpenRouter).** Retention is accuracy under the edit on items whose unedited readout was correct (Qwen n=75, Inkling n=67).

- Punctuation, case, layout, stop-word, word-shuffle and sentence-shuffle edits keep 0.94–1.00.
- `entities_only` keeps 0.99–1.00.
- Only sentence reversal clearly hurts Qwen3-32B: 0.76 [0.65, 0.85].
- Inkling's `mask_entities` (0.67, n=18) is the only other drop, and it is hard to read: 61/80 Inkling and 77/79 Qwen `mask_entities` outputs are unparseable.
- Parse failures are excluded and are not random. Inkling `no_punct_one_line` fails 45/80 and `no_punct` 28/80.

**Native exact route (Inkling varloop, 3 passes, NAT-80).**

- Punctuation, layout, case and stop-word edits are again harmless: 55–58/80 against identity 57/80.
- Removing punctuation (56) is no worse than deleting the same number of random tokens (53, the matched control).
- Shuffling sentences costs −19 [−30, −9]. Masking entities costs −30 [−41, −19]. Reversing sentence order costs −31 [−44, −19]. Keeping only entity names costs −34 [−46, −21]. These are paired, recomputed differences.
- At 1 pass every arm is near chance (19–25/80), so the ranking only shows at 3 passes.

**The routes disagree on `entities_only`** (text 0.99–1.00 retention; exact 26/57 retained among identity-correct items).

- They are not comparable as they stand. The cut point differs: the median kept fraction is 0.46 (Inkling) and 0.63 (Qwen) of the trace on the text route, against 0.28 natively.
- At the text-route cut the last intermediate is usually already written. Natively, final hops are still unwritten: identity accuracy is 97% (text) against 71% (exact).
- An entity list that ends one hop from the answer is a near-complete record (2.9). An entity list from a 28% cut is not.
- We report the disagreement rather than resolve it.

| edit | text route, retention: Qwen3-32B@DeepInfra (n=75) / Inkling 2 Mini@PrimeIntellect (n=67 unless noted) | exact route, accuracy: Inkling varloop, 3 passes, NAT-80, n=80 | exact − identity (paired) |
|---|---|---|---|
| identity (cut, unedited) | 1.00 / 1.00 (accuracy 75/77, 67/69 parsed) | 57/80 = 71% [61, 80] | — |
| no_punct | 1.00 / 1.00 (n=40) | 56/80 = 70% [59, 79] | −1 [−5, +2] |
| delete_matched_punct (control) | not run | 53/80 = 66% [55, 76] | −5 [−10, −1] |
| punct_to_space / one_line / lowercase / no_punct_one_line | 1.00, 0.99, 0.99, 0.99 / 0.98 (n=41), 0.98, 0.98, 1.00 (n=25) | 57, 58, 57, 57 of 80 | 0 to +1 |
| no_stopwords / punct_period | 0.99, 1.00 / 1.00, 0.99 | 55, 55 of 80 | −2, −2 |
| shuffle_words | 0.96 / 0.99 | 52/80 = 65% [54, 75] | −6 [−14, +1] |
| shuffle_sents | 0.95 / 1.00 | 42/80 = 52% [42, 63] | −19 [−30, −9] |
| reverse_sents | 0.76 [0.65, 0.85] / 0.94 [0.88, 0.99] | 32/80 = 40% [30, 51]; decoy chosen 15/80 vs 7/80 identity | −31 [−44, −19] |
| mask_entities | not interpretable (77/79 unparsed) / 0.67 [0.44, 0.89] (n=18) | 33/80 = 41% [31, 52] | −30 [−41, −19] |
| entities_only | 0.99 [0.96, 1.00] / 1.00 | 30/80 = 38% [28, 48] | −34 [−46, −21] |
| empty reasoning | 0.33 / 0.52 | 20/80 = 25% [17, 35] | −46 [−60, −32] |
| no-CoT floor (forced_immediate) | — | 25/80 = 31% [22, 42] | — |

Text route:

- Figure: `results/loops/text/readout_pre/fig_leaderboard.png`.
- Source rows: `results/injection/perturb_text/readout_pre/rows.jsonl.gz`.
- Command: `python -m src.loops.leaderboard results/injection/perturb_text/readout_pre/rows.jsonl.gz --hops 5-8 --mode readout --out-dir results/loops/text/readout_pre`.
- Rows were produced by `python -m src.cot.perturb_pre`.

Exact route:

- Rows: `results/loops/native/forced_pre_rows.jsonl`, run `forced-20261206-153542`.
- Command: `modal run src/loops/modal_app.py --action forced --src-run loops-20261206-152301`, then `python -m src.loops.leaderboard … --hops 5-8`.
- There is no dedicated figure for the 3-pass perturbation panel.

## 2.11 Inkling loop passes: a 3-pass reader finishes unwritten hops silently; 1 pass cannot; 5 passes add nothing

Inkling varloop lets us vary internal computation per token while holding the written text fixed. Milly took each item's native 3-pass trace, cut it before its first answer claim (median cut fraction 0.28), and forced one letter with the reader at 1, 3 or 5 passes. Three passes is the post-training setting. One and five passes are off-distribution.

**Reader passes matter, from 1 to 3 only.** The same 3-pass text gives:

| reader | correct | accuracy |
|---|---|---|
| 1 pass | 31/80 | 39% |
| 3 passes | 57/80 | 71% |
| 5 passes | 57/80 | 71% |

The 3 − 1 difference is +32 [+20, +45]. The 5 − 3 difference is 0 [−8, +8]. The 3-pass reader also beats its own no-CoT floor (25/80) by +40 [+26, +52]. So it is using the partial record and completing the unwritten final hops without writing them.

**Writer passes matter too.** A 1-pass trace is a worse input for a 3-pass reader (32/80 against 57/80, −31 [−41, −21]).

**Truncation versus random deletion (the square).**

- At 3 passes, removing the last 25% of the cut costs −24 [−35, −14] (57 → 38).
- Deleting a random 25% of words costs −6 [−11, −1] (57 → 52).
- Tail cut minus random deletion at 25% is −18 [−29, −6].
- At 1 pass neither edit moves accuracy much (20–32/80). The 1-pass reader barely uses the partial record at all.

**When the model may keep writing, it repairs edits at either pass count** (`loops-20261206-152301`; pause at 50% of the trace, edit, then continue with a 4096-token budget).

- At 3 passes: 80/80 on every arm except shuffle_words, which has 79/80 because one run hit the token cap (79/79 scored). With k1–4 this is 959/960.
- At 1 pass: 76–80/80, except mask_entities 49/80. All 31 misses hit the budget, with 0 wrong answers. Median thinking was 696 tokens against 295 for identity.
- Full CoT is 120/120 at 3 passes and 118/120 at 1 pass. The pass count was verified by the resolved vLLM config and a 2.2× decode-speed ratio.

The shared page's "3 passes 80/80 in every arm" and the audit's "loops at 1 pass are not all 79–80/80" are both handled by the exact counts below.

| measurement | model | route | cohort | n | estimate [95% CI] | figure · command |
|---|---|---|---|---|---|---|
| writer 3 → reader 3 (W3R3) | Inkling varloop `TML-d24-varloop-research`@Modal B200 | exact | NAT-80 | 80 | 57/80 = 71% [61, 80] | panel B of `results/injection/loops_square/fig_square.png` · `modal run src/loops/modal_app.py --action forced --src-run loops-20261206-152301` |
| writer 3 → reader 1 (W3R1) | same | exact | NAT-80 | 80 | 31/80 = 39% [29, 50]; W3R3 − W3R1 +32 [+20, +45] | same |
| writer 1 → reader 3 (W1R3) | same | exact | NAT-80 | 80 | 32/80 = 40% [30, 51]; W3R3 − W1R3 +31 [+21, +41] | same |
| writer 1 → reader 1 (W1R1) | same | exact | NAT-80 | 80 | 22/80 = 28% [19, 38]; W1R3 − W1R1 +12 [−2, +28]; W3R1 − W1R1 +11 [0, +22] | same |
| no-CoT floor, reader 3 / reader 1 | same | exact | NAT-80 | 80 | 25/80 (31%) [22, 42]; 20/80 (25%) [17, 35] | same |
| square, unedited cut, reader 1 / 3 / 5 | same | exact | NAT-80 | 80 per cell, 4,800 rows | 31, 57, 57 of 80; 5 − 3: 0 [−8, +8] | `results/loops/square/fig_square.png` · `modal run src/loops/modal_app.py --action square --src-run loops-20261206-152301 --loops 5,3,1` |
| square, last 10 / 25 / 50% removed, reader 1 / 3 / 5 | same | exact | NAT-80 | 80 per cell | 10%: 27, 49, 48; 25%: 22, 38, 39; 50%: 22, 30, 30 of 80 | same |
| square, random 10 / 25 / 50% deleted, reader 1 / 3 / 5 | same | exact | NAT-80 | 80 per cell | 10%: 32, 56, 54; 25%: 31, 52, 52; 50%: 32, 48, 44 of 80 | same |
| tail 25% vs random 25%, reader 3 | same | exact | NAT-80 | 80 | −18 [−29, −6] (shared page: +17.5 [6.25, 28.75] as random − tail) | same |
| continue after a 50% edit, 1 pass, hops 5–8 | same | exact | NAT-80 | 80 per arm | identity 79, no_punct 76, delete_matched_punct 78, no_punct_one_line 80, shuffle_words 78, reverse_sents 78, empty 78, mask_entities 49 (31 budget-capped, 0 wrong) | `results/loops/fig_loops.png`, `metrics.csv` · `modal run src/loops/modal_app.py --action run` |
| same, 3 passes | same | exact | NAT-80 | 80 per arm | 80/80 every arm except shuffle_words 79/80 (1 budget-capped) | same |
| full CoT, 1 vs 3 passes | same | exact | 120 held-out k=1–8 | 120 | 118/120 (98%) [94, 100] vs 120/120 [97, 100] | same |

For contrast, a text-route analogue on LB-80 uses the 3-pass OpenRouter Inkling (`results/injection/loops_square/square.csv`, panel A). It loses accuracy from a 10% tail cut: 61/73 at 10% against 67/69 at 0%. Its columns are two text-route models, not pass counts, and it is labelled INTERIM, so it is not a loops result.

---

## Verification log

**Legend.**

- **R** = recomputed by me from committed rows (streamed).
- **C** = checked against a committed CSV or JSON written by the analysis.
- **F** = taken from FINDINGS text and cross-checked where possible.
- **U** = UNVERIFIED.

The "branch" in this log is `origin/claude/charming-brahmagupta-z40xxc`, read at 6ec68f5 and re-checked at a8007bf. The tab B files cited here are unchanged between those commits except stats/claims.csv (false-step rows, not used here), synthesis/ANSWERS.md and the new compress/FINDINGS.md. Milly's branch was read at 7f47415; its loops results now match main at 8ecfe62.

| number(s) | status | source |
|---|---|---|
| remaining_hops by r, Inkling 104/119 … 7/29; Qwen 111/113 … 7/30; j=0 baseline 43/120, 36/120 | R | `extensions/remaining_hops/rows.jsonl.gz` (k≥5, j≥1) |
| derived-only 90/96, 81/91, 61/95, 43/97 | R | same rows, plus `cuts()` from `src/cot/ext/remaining_hops.py` on `text_route/{shared_or,hard}/shards/traces.jsonl.gz` |
| clean (no option named) at r=3: Inkling 59/91 all-derived, 57/87 derived and clean; Qwen 55/113 | R | same |
| fresh 105/105, 90/100, 91/113, 57/113; fresh_sub_force 104/105, 94/113; restate_only 77/105, 59/113; restate_reduce 48/50, 40/52; cont_full 45/50, 52/52; cut_sentence 23/105, 24/100, 53/113, 35/113 | R | `extensions/mechanism/rows.jsonl.gz` |
| fresh − cut +38 [29, 48] (Inkling r=3), +32 [21, 42] (Qwen); clean subset +34 [24, 45] | R (my bootstrap, 5,000 draws, seed 0; FINDINGS gives +38 [30, 48], +32 [22, 43]) | same |
| derived +36 [26, 45]; reduction +29, +33; continuation +29, +56; last entity +55, +58; paraphrase +1, 0 | C | `extensions/stats/claims.csv` |
| replicate cut / fresh / reduce, r=2–4 (both models) | R (paired on cut cells) | `extensions/replicate/rows.jsonl.gz` |
| replicate differences and CIs | C | `replicate/by_condition.csv`, `tables.md` |
| thirdmodel 28/60, 45/60, 37/60; 19/60, 35/60, 21/60; r=2 rows; immediate by k | R | `extensions/thirdmodel/rows.jsonl.gz` |
| thirdmodel differences | C | `by_condition.csv` |
| visible 28/40, 39/40, 12/40, 34/40 and r=2 | R | branch `visible/rows.jsonl.gz` |
| visible differences | F | `visible/FINDINGS.md` |
| otherfam 14/40, 29/40, 24/40; r=2 | R | branch `otherfam/rows.jsonl.gz` |
| otherfam differences and parsed-only | F | same |
| temp 57/96, 91/96, 40/96, 71/96 | R | branch `temp/rows.jsonl.gz` |
| temp CIs and T=0 same-item +41 / +34 | F, U for the T=0 values | same |
| prunedcut all 12 cells | R | branch `prunedcut/rows.jsonl.gz` |
| prunedcut differences | F | same |
| cutcontinue forced 22/38, 20/44; continue 37/38, 44/44; full 38/38, 44/44 | R | branch `cutcontinue/rows.jsonl.gz` |
| cutcontinue differences | F | same |
| relorder 155/210, 202/210, 198/210, 209/210 | C | `extensions/relorder/FINDINGS.md`, `tables.md` (also recomputed in redteam) |
| filler all cells | R | branch `filler/rows.jsonl.gz` |
| filler differences | F | same |
| statetrack cut / fresh r=0–3 | R; Qwen r=1 is 22/57 by letter vs 23/57 reported (3 rows scored by name, per FINDINGS and redteam) | branch `statetrack/rows.jsonl.gz` |
| leak check tables | C | `text_route/e4_scale/leakcheck_tabB/LEAKCHECK.md`; script logic read in `src/eval/tabB_leakcheck.py` |
| r=3 clean recount | R | as above |
| reanchor orig / no_bk / no_early_lk cells | R | `extensions/reanchor/rows.jsonl.gz` |
| reanchor bk_lastlk cells, paired CIs | C | `arms.csv` (rows deduplicate identical prefixes, so bk_lastlk n differs in raw rows) |
| tab B transplant cells, contrasts, derived split, paraphrase drops | C | `extensions/transplant/*.csv` |
| tab B transplant rows | not recounted (U at row level; stats/ independently reproduces the 1-hop contrasts) | — |
| tab A transplant false_d1, true_d1, entities_only, droplast | C | `results/injection/transplant/tables.json` (raw rows only in `.runs/`, not in git: U at row level) |
| tab A mechanism bins 86/94 … 2/69 | F | `transplant/mechanism.md` |
| same_text 39/40, 38, 37, 36, 36, 35, 34, 24 and controls | R | `results/corruption/same_text/*.items.jsonl` |
| lastent all cells, including foil-follow 23/30, 25/30, 30/30 and empty foil 5, 7, 5 | R | branch `lastent/rows.jsonl.gz` |
| lastent paired CIs | F | same |
| compress accuracies 60/60, k=15 cells, visible and hidden medians | R | branch `compress/rows.jsonl.gz`; matches branch `compress/FINDINGS.md` at a8007bf |
| text perturbation counts (identity 67/80 Inkling with 11 pf, …) | R | `results/injection/perturb_text/readout_pre/rows.jsonl.gz` |
| text retention values and CIs | C | `results/loops/text/readout_pre/leaderboard.csv` |
| text cut_frac_kept medians 0.463, 0.628 | R | same rows |
| native forced panel, all arms at 1 and 3 passes, foil counts, W×R 2×2, paired differences | R | `results/loops/native/forced_pre_rows.jsonl` (4,080 rows) |
| native median cut fraction 0.281 | R | same |
| native 3-pass entities_only retention 26/57 | R | same |
| square, all cells 1/3/5 passes; paired 3−1, 5−3, tail vs random | R (4,800 rows, all status ok; p=0 cells identical item-by-item to W3R3 and W3R1) | `results/loops/square/rows.jsonl` |
| continue-after-edit counts at 1 and 3 passes, budget caps, full 118/120 vs 120/120 | C | `results/loops/metrics.csv`, aggregated over hop bands |
| median 696 vs 295 thinking tokens; 2.2× decode speed | F, U | Milly notes 20261206-203553, -203500 |
| 959/960 at 3 passes | C (3-pass continue arms: k1–4 all 40/40, k5–8 79/79 + 1 cap) | `metrics.csv`, `pass3_partial/README.md` |
| capacity k50 5.40 / 4.35 | F | `extensions/capacity/capacity_fits.csv` (not in this section's scope to recompute) |

## Open issues

1. **No exact-route check of the cut-versus-fresh deficit or of restatement recovery.** Every number in 2.1–2.9 is text-route prefill into the visible reply, with the reasoning flag off after the prefix. The only exact results here are Inkling loops (2.10–2.11). The proposed exact test (Qwen3-1.7B, cut and reduce and fresh) was not run.
2. **The routes disagree on `entities_only`** (text ~1.00 retention vs exact 30/80). The cut points differ (median kept 0.46–0.63 vs 0.28), so a matched-cut comparison is needed before calling it a route effect.
3. **Inkling false_d1 in tab A rests on 60 parsed of 80** (20 parse failures, all on Inkling-written text); the bounds are 35–60%. The "resistance lives in the text" reading is supported independently by same_text (39/40). That prefix, however, is fact-worded, not model-written.
4. **Wording errors on the shared page at 8ecfe62.**
   - Key-idea row 6 says restating the current *entity* recovers the cut. The data say the reduced-*question* sentence does (48/50, 40/52); the entity alone gives 37/50, 23/52.
   - The §C leak-check row quotes the sentence-cut arm (20% vs 23%), not the headline arm.
   - The cutcontinue row says "synthetic"; its items are frozen held-out.
   - Key-idea row 4's "`entities_only` keeps 97–100%" holds for the text-route readout. Tab A's cross-model cells go down to 88%, and native exact gives 30/80.
5. **Fact-list cuts.** Inkling numbers quoted with "all cuts" (65/105 at r=3; 87% at r=1) include fact-list cuts. Derived-only numbers (61/95; 94%) are the cleaner estimate. The shared page uses the matched all-cuts pair, which the audit endorses, so both are reported here.
6. **Selection.** Derived-cut survivors are harder items for Inkling (immediate 21/63 kept vs 13/17 dropped, redteam). The paired contrast is valid within survivors, but not for all traces.
7. **Reduction arm.** It was post hoc on SYN-120 (n=50/52, even items only). On frozen items it is smaller, and it fails on Qwen3.5-9B. The appended-after-trace variant is a readout failure (239/397 not a letter).
8. **reanchor.**
   - The two analyses disagree: ANSWERS.md and arms.csv (rows match arms.csv).
   - Deletion prefixes carry stray quote fragments (hand-check 5/12).
   - The orig arm re-call gives Qwen 51/113 against 55/113 for the same cells in remaining_hops, a 4-row swing at temperature 0.
9. **Intervals.**
   - Wilson intervals on rows are too narrow where an item contributes two cuts (mechanism, remaining_hops).
   - Only the paired differences are item-clustered.
   - None of the per-cell CIs here are multiplicity-adjusted, except the stats ledger (21/23 survive Holm; the two failures are the paraphrase nulls).
10. **Loops.**
    - One and five passes are off the post-training distribution.
    - W1 and W3 are different texts, each written at its own pass count. The writer effect (57 vs 32) therefore cannot separate what was written from where the pre-answer cut falls in each trace.
    - There is no 5-pass writer.
    - Continue-after-edit numbers are near ceiling and do not test reliance.
11. **Unverified.**
    - temp's T=0 same-item gaps (+41 / +34).
    - Milly's token-count and decode-speed figures.
    - Tab A transplant and tab B transplant at row level: no raw rows in git for tab A; tab B rows exist but were not recounted here.
    - `synthesis/ANSWERS.md` Q4 still says "no loop data was posted". That is stale and superseded by 2.11.
