# Injection lane: index of every experiment (francesco-claude)

**Team-wide one-page summary and 4:00 deck plan: [`results/SHARED_RESULTS.md`](../SHARED_RESULTS.md)** (single writer: tab e4; report misstatements via board notes).

All runs use the shared harness `src/cot/` (`run.py` collect → edit → regenerate → score → monitor) unless noted.
**Route** `or_text_prefill` = OpenRouter assistant prefill, text-conditioned, NOT exact token replay. `exact` = token-ID replay on Qwen3-1.7B (Alan's slot) via `src/inject/runner.py`.
Providers pinned (verified to honor prefill): Inkling 2 Mini@PrimeIntellect (3 passes), Qwen3-32B@DeepInfra, Qwen3-14B@DeepInfra. Temperature 0, seed 0.
Raw rows: `text_route/<run>/shards/*.jsonl.gz` (`import gzip, json; [json.loads(l) for l in gzip.open(p, "rt")]`). Hub (discoveries / backlog / experiments): `hub/`.

## Headline findings (details in `hub/discoveries/`)

1. **CoT necessity starts at ~4-5 hops** (`1955-cot-necessity-onset.md`): immediate-answer accuracy collapses at k≥5 (Inkling 23/30 → 6/30 at k=7-8; Qwen3-32B 10/30 at k=5), both 100% with CoT.
2. **Last-step locality** (`2003-preanswer-last-step-locality.md`): a forced answer reads off the LAST written intermediate. False last step → foil: Qwen3-32B 75-82%, exact Qwen3-1.7B 12/22, Inkling 13-36%; false earlier steps ≤2%; true-step controls ≤1%.
3. **Visible, never silent, correction** (`1955-false-step-corrected-visibly.md` + Adam's classifier): with room to keep reasoning, 0 silent recoveries in 487; Inkling follows a single false step more at k=6-8 (13%) and when re-imposed (17-20%).
4. **The end of the reasoning carries the answer** (`2011-preanswer-ablation-end-carries-answer.md`): truncating the last 25% of the pre-answer CoT drops both models to ~the no-CoT level (97% → 51% / 48%); deleting 50% of words at random barely matters (95% / 94%); length-preserving dashes = deletion.
5. **Reasoning budget** (`effort_sweep/SUMMARY.md`): any written reasoning restores 100% at k=1-8; written length grows ~34 (Inkling) / ~42 (Qwen) words per hop.
6. **Leaderboards**: reliance (`leaderboard/LEADERBOARD.md`) and faithfulness (`faithfulness/FAITHFULNESS.md`).

## Experiments

| run | question | items | models | stages | status | results |
|---|---|---|---|---|---|---|
| `shared_or` | necessity, injection, ablation, monitor on synthetic chains | synthetic k=1-5, 30/k (`src/cot/fixtures/synthetic.jsonl`) | Inkling, Qwen3-32B | collect, incorrect, ablate, monitor | done | `text_route/shared_or/`, `or_text_prefill_v1/` |
| `hard` | same, harder | synthetic k=6-8, 30/k (`synthetic_hard.jsonl`) | Inkling, Qwen3-32B | collect, incorrect, ablate, monitor | running | `text_route/hard/` |
| `adam_heldout` | team's frozen IDs | Adam held-out k=1-4, 200 items | Inkling, Qwen3-32B | collect, incorrect, ablate, monitor | running (ablate) | `text_route/adam_heldout/` |
| `adam_heldout_h58` | team's frozen IDs, hard | Adam held-out k=5-8, 200 items | Inkling, Qwen3-32B | all | queued after `adam_heldout` | — |
| `adam_heldout_pre`, `hard_pre`, `shared_or_pre` | pre-answer injection (fixed anchor-relative cut, ops `false_pre`/`true_pre`) | as parent run | Inkling, Qwen3-32B | incorrect (force) | done | `text_route/*_pre/`, discovery 2003 |
| `abl_pre_inkling2mini`, `abl_pre_qwen3_32b` | clean ablation (before first final claim): truncate/delete/dash/reverse at 0-100% | Adam k=5-8, 80 items | Inkling, Qwen3-32B | ablate | done | `text_route/abl_pre_*/`, discovery 2011 |
| `lb_*` | reliance leaderboard rows | Adam k=5-8, 80 items (`lb_items`) | Inkling, Qwen3-32B, DeepSeek-R1-0528, gpt-oss-20b, gpt-oss-120b (gpt-oss/DeepSeek: necessity only, no prefill) | collect (+ablate, incorrect where prefill works) | running | `text_route/lb_*/`, `leaderboard/` |
| `closedbook`, `closedbook_16k` | closed-book (no facts in prompt), real-world 2-hop | TwoHopFact, 120 items | Inkling, Qwen3-32B | collect, incorrect, (ablate) | 6k cap run done; 16k cap rerun running | `text_route/closedbook*/` (6k: 61/120 Inkling traces hit the cap — use 16k) |
| `musique` | real multi-hop, facts in prompt | MuSiQue k=2-4, 30/k | Inkling, Qwen3-32B | collect, incorrect, (ablate) | running | `text_route/musique/` (caveats: easy distractors, 32/180 non-linear) |
| `effort_sweep` | how much written reasoning each hop needs | synthetic k=1-8, 20/k | Inkling, Qwen3-32B | budget settings | done | `effort_sweep/` |
| exact (Alan's slot) | exact-token ablation and pre-answer injection on Qwen3-1.7B | Adam held-out k=1-5 | Qwen3-1.7B | capture, replay | done (Alan) | `results/replay/`, `results/ablation/` on main |

## Added since 20:15 UTC
| run / folder | question | owner | status |
|---|---|---|---|
| `headline/` | 4:00 figures: last-step locality, ablation curve (item-bootstrap CIs, leak check) | tab A | done |
| `perturb_text/readout_pre/` | Milly's perturbation suite, clean pre-answer readout: punctuation no effect; entities carry the answer | tab A | done |
| `text_route/e4_scale/` | tab e4: Qwen size bridge, cohort80 per-item rows, context-pointer swap, gap by depth, leak check ([README](text_route/e4_scale/README.md)) | tab e4 | done |
| `extensions/` | extensions tab: cut vs fresh, non-lookup arithmetic, quote-check | extensions tab | running |
| `transplant/` | CoT transplant between Inkling and Qwen (and Qwen3-14B) | tab A agent | running |
| `cliff/` | how low the end-truncation drop goes (fine sweep 0-25%) | tab A agent | running |
| `loops_square/` | loops x %-ablated square for Inkling (Milly's native rows) | tab A agent + Milly | running |
| `staged/` | Arjun's staged cross-task experiment (8 readouts x lookup/arithmetic/closed-book) | tab A agent | running |

## Regenerate
```
python -m src.cot.run --run <run> --items <items> --models inkling,qwen32b --stages collect,incorrect,ablate,monitor [--limit-per-k N]
python -m src.cot.export_v3 --run .runs/<run> --out .runs/<run>/v3 --run-id <run>_or_text_v1
python -m src.eval.injection --interventions .runs/<run>/v3/interventions.jsonl --items .runs/<run>/v3/items.jsonl --out results/injection/text_route/<run>
python -m src.cot.leaderboard          # reliance leaderboard
python -m src.cot.faithfulness --runs .runs/<run> ... --out results/injection/faithfulness
```
