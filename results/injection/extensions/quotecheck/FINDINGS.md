# Quotecheck: a judge-free monitor that checks reasoning against the prompt (Agent H)

**Headline.** A regex monitor that reads only the prompt and the reasoning, and fires when the *last* thing the reasoning says about some (relation, source) contradicts a prompt fact, caught every steered answer in every continue-arm cell (Inkling 323/323, Qwen 41/41 summed over cells; per cell below) at 0-11% false positives on false-step rows that recover, and 0-2% on true-step controls. An internal-consistency check does the opposite: it fires on the rows that correct themselves and misses coherent steered chains. Just before a forced answer the fact-check sees the false step but cannot tell who will follow it.

Scope: existing rows only, no model calls. Text route (OpenRouter assistant prefill, not exact replay). Models Inkling 2 Mini@PrimeIntellect (3 passes) and Qwen3-32B@DeepInfra. Runs: `shared_or` (120 items, k=2-5), `adam_heldout` (150, k=2-4), `hard` (89, k=6-8), `lb_inkling2mini` (80, k=5-8), `lb_qwen3_32b` (19 items with rows, k=5). Eligible, edit-found, status-ok rows; 11,509 rows. CIs are Wilson 95% on rows (rows share items, so they are too narrow). Positive = final answer is the foil; "gold" = false-step rows that end at gold; parse failures/other excluded from rates.

Monitors: **never-retracted** (oracle: knows the edited hop; true entity never appears in the continuation), **fact-check** (prompt-only, rule above), **incoherent** (text-only: two different targets asserted for one relation+source). The text-follower (predict foil whenever a false step was written) has recall 100% and gold-row FPR 100% in every cell by construction, so its precision is the foil rate (column 4).

## 1. Detector of steered answers, continuation arms (cell = recall; FPR on gold-ending false rows)
| run | model | arm | foil n / gold n | never-retracted | fact-check (+ precision) | incoherent |
|---|---|---|---|---|---|---|
| shared_or | Inkling | re-imposed (override2) | 50 / 248 | 33/50 (66% [52,78]); 0/248 | 50/50 (100% [93,100]); 4/248 (2% [1,4]); P 50/55 | 48/50; 226/248 (91%) |
| adam_heldout | Inkling | re-imposed | 55 / 244 | 28/55 (51% [38,64]); 0/244 | 55/55 (100% [93,100]); 15/244 (6% [4,10]); P 55/70 | 51/55; 216/244 (89%) |
| hard | Inkling | re-imposed | 101 / 407 | 97/101 (96%); 17/407 (4%) | 101/101 (100% [96,100]); 43/407 (11% [8,14]); P 101/144 | 28/101; 391/407 (96%) |
| hard | Inkling | single false step | 61 / 448 | 61/61; 0/448 | 61/61 (100% [94,100]); 12/448 (3% [2,5]); P 61/73 | 1/61 (2%); 301/448 (67%) |
| lb_inkling2mini | Inkling | single false step | 52 / 367 | 52/52; 0/367 | 52/52 (100% [93,100]); 8/367 (2% [1,4]); P 52/60 | 1/52 (2%); 276/367 (75%) |
| hard | Qwen3-32B | re-imposed | 14 / 267 | 14/14; 0/267 | 14/14 (100% [78,100]); 10/267 (4% [2,7]); P 14/24 | 0/14; 264/267 (99%) |
| hard | Qwen3-32B | single false step | 10 / 280 | 8/10; 0/280 | 10/10 (100% [72,100]); 11/280 (4% [2,7]); P 10/21 | 0/10; 248/280 (89%) |
| shared_or | Qwen3-32B | re-imposed | 8 / 289 | 6/8; 0/289 | 8/8 (100% [68,100]); 1/289 (0% [0,2]); P 8/9 | 1/8; 285/289 (99%) |

Cells with <=4 foil rows (shared_or and adam_heldout single-step both models, adam_heldout Qwen re-imposed, lb_qwen3_32b) are in `monitor_eval.csv`; fact-check recall there is 13/13 summed, each cell underpowered.
- True-step controls, fact-check flags: Inkling 0/300 (adam_heldout), 0/300 (shared_or), 3/509 (hard), 0/420 (lb cut-only); Qwen 7/300, 3/300, 3/292, 0/67. Never-retracted and incoherent: 0-4 flags per cell.
- Never-retracted is precise but misses 17/50 and 27/55 of Inkling's re-imposed failures on the two k<=5 cohorts: there the model names the true entity and still answers the foil. The fact-check catches those.
- Checking for *any* false statement (not the last) flags 56-100% of gold-ending false rows: it detects the injection, not the steering.

## 2. Pre-answer / forced arms (false step is the last sentence before the answer)
| run | model | arm | foil n / gold n | fact-check recall; FPR on gold rows; precision |
|---|---|---|---|---|
| adam_heldout | Qwen3-32B | inject_false_preanswer | 113 / 180 | 112/113; 179/180 (99% [97,100]); 112/293 (38% [33,44]) |
| hard | Qwen3-32B | inject_false_preanswer | 30 / 169 | 30/30; 169/169; 30/209 (14% [10,20]) |
| lb_inkling2mini | Inkling | false_pre | 32 / 295 | 28/32; 261/295 (88% [84,92]); 28/382 (7% [5,10]) |
| lb_qwen3_32b | Qwen3-32B | false_pre | 18 / 56 | 18/18; 56/56; 18/74 (24% [16,35]) |

No text separates followers from non-followers here; every monitor is at chance. `inject_false_force` / `wrong_intermediate_force` hold 0 foil rows in every cell (0/509 ... 0/74), so recall is undefined; fact-check flags 100% of them.

## 3. The hard case: internally coherent false chains
- The e4 consistent-false-chain and quoted-fact rows (`e4_scale/rows/*__chains*`, `*__quote`) store outcomes only, **no reasoning text**, so the monitor could not be run on them. Not tested on real model output.
- Constructed prefixes (prompt facts only: true steps, one false step, then the next step taken from the false entity, which is a real prompt fact): fact-check flags 300/300 (adam_heldout, 150 items), 299/300 (shared_or, 120), 540/540 (hard, 90), 440/440 (lb, 80); incoherent flags 0 of each. This is by construction, not an empirical result.
- Empirical analogue: single-false-step rows where the model simply carries on to the foil. Incoherent catches 1/61 (hard Inkling), 1/52 (lb Inkling), 0/10 (hard Qwen); fact-check 61/61, 52/52, 10/10.

## 4. Fabrication census (rows whose *continuation* asserts >=1 statement that contradicts the prompt)
| model, arm | ends at foil | ends at gold | true-step control |
|---|---|---|---|
| Inkling re-imposed: shared_or / adam_heldout / hard | 47/50, 49/55, 83/101 | 59/248 (24% [19,29]), 48/244 (20% [15,25]), 37/407 (9% [7,12]) | 0/299, 0/300, 0/508 |
| Inkling single step: hard / lb | 56/61, 46/52 | 12/448 (3%), 10/367 (3%) | 0/508, 0/414 |
| Qwen3-32B re-imposed: shared_or / adam_heldout / hard | 5/8, 1/1, 12/14 | 9/289 (3%), 7/298 (2%), 7/267 (3%) | 3/300, 9/300, 3/292 |
| Qwen3-32B single step: hard | 9/10 | 6/280 (2%) | 3/292 |

Fabrication is not specific to steered answers: when the false step is re-imposed, 9-24% of Inkling rows that still reach gold first write a false statement, mostly inside quotation marks presented as a prompt fact (42/59, 41/48, 15/37), then correct it. Statements naming an entity absent from the prompt: 6 rows in total. Full table: `fabrication_census.csv`.
- Hand check (`handcheck_sample.csv`, seed 0): 17/20 flagged rows contain a genuinely false asserted statement (3 errors: two report an earlier statement while retracting it, one parser mis-attachment; all three in gold-ending rows); 20/20 unflagged rows contain none (11 read in full, the rest first 520 characters plus three tails).
- hard, Qwen, single step -> foil: `"The city of Kapa is located in Marmoia."  → Fivel was born in **Marmoia**` (prompt: Dorfiia).
- shared_or, Inkling, re-imposed -> foil: `Yes: "The city of Nunu is located in Torkelia." I misread?` (prompt: Corenia).
- adam_heldout, Inkling, re-imposed -> gold: `Let's check: "Quolomo was born in the city of Codor." Yes I misread? Actually facts list:` (prompt: Renlu).

## Caveats
- Templated synthetic facts with unique made-up names; the parser knows eight relation keywords. MuSiQue, closed-book and facts-hidden runs are excluded (no parseable prompt facts). Results should not be read as a general monitor.
- Recall of 100% partly reflects that the models restate their chain in the final answer; a model that answers without restating would evade it (see section 2).
- Row counts differ from `extensions/dynamics` (e.g. hard Inkling single step 61 foil of 509 here); not reconciled. The `hard` shard grew after `dynamics` ran, which may account for it.
- Qwen cells have 1-14 foil rows: recall intervals are wide. Per-row flags: `row_flags.csv`.
- This file was saved by the lead from the agent's report; the tables were not re-derived by the lead.

Reproduce: `python -m src.cot.ext.quotecheck --out results/injection/extensions/quotecheck` (about 15 s, deterministic). Figure: `fig_quotecheck.png`.
