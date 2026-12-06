# Tab e4 experiments (francesco-claude, injection lane) — index

Branch `claude/exciting-edison-xm96pe`. **Route for everything here: `or_text_prefill`** (OpenRouter assistant prefill, text-conditioned, NOT exact token replay). Temperature 0, seed 0, `COT_MAX_TOKENS=12000` (0 CoT cap hits).
**Items:** Adam's frozen `data/items.jsonl`, split heldout, k=5-8 (`order` 200-399), 50 per k = 200 items, converted by `src/cot/team_items.py` (prompt rebuilt byte-identical to the frozen `question`, asserted).
**Models:** Qwen3-14B @DeepInfra (`qwen14b`), Qwen3-30B-A3B @DeepInfra (`qwen30a3b`), Qwen3.5-9B @PrimeIntellect (`qwen35_9b`). Prefill honoring verified 19:56 UTC (Qwen3.5 on DeepInfra ignores prefill and is not used).
**Foil** = the answer of the foil chain (`foil_path`); "followed" = answer is the foil. CIs are Wilson 95% on rows unless stated.

## Files

| path | what |
|---|---|
| `fig_e4.png/.pdf` | main 3-panel figure: necessity, last-step forced readout, consistent false chain |
| `fig_budget.png` | recovery-budget curve |
| `SCALE_BRIDGE.md`, `scale_bridge.csv` | immediate vs CoT and single false step tables by model x hop x arm x d |
| `CHAINS.md`, `chains.csv` | two-step chain edits (consistent / broken / last-only) |
| `BUDGET.md` | budget curve table |
| `CTX_SWAP_raw.txt` | context-swap tallies (clean vs leak) |
| `leaderboard_rows.csv` | one row per model for tab A's reliance leaderboard (with ablation columns) |
| `rows/` | **every row of every experiment**, text fields removed (`<model>__<experiment>.jsonl.gz`), `MANIFEST.json` with counts and hashes |
| `shards/<model>/` | v3 `items` + `traces` (with `reasoning_text`) for the faithfulness leaderboard |

Raw rows with full texts (CoT, continuations, edited prefixes, ~110 MB) are in the tab e4 checkout under `.runs/e4_scale_<m>/` and `.runs/e4_abl_<m>/`; every command below regenerates them.

## Experiments

| # | experiment | rows file | command (per model `<m>`) | headline | board note |
|---|---|---|---|---|---|
| 1 | immediate vs full CoT | `traces` | `python -m src.cot.run --run e4_scale_<m> --items .runs/e4_scale/src_items.jsonl --models <m> --stages collect --limit-per-k 50` | immediate at chance for k>=6 (22-29% pooled k=5-8), CoT 99.5-100% | `9ec39118` |
| 2 | single false step at hops 1,4-7 (continue / force / pre-answer / cut_only / override2) | `interventions` | `... --stages incorrect --hops 1,4,5,6,7 --regens force,continue --overrides 2` | pre-answer forced readout follows only at d=k-hop=1 (86/90, 90/95, 81/83 clean cuts = answer not written beyond the option list; matched true control 0/287) vs d>=2 2/748; d=1 gap vs k: `fig_gap_by_k.png`; continue follows 3-6% (Qwen3), 24% (Qwen3.5-9B) | `bcb1fe2d`, `382411f5` |
| 3 | forced-readout ablations | `ablation` | `python -m src.cot.run --run e4_abl_<m> --stages ablate --ablate-ops truncate,delete --fracs 0,0.5,1.0` | delete50 harmless (96-100%), truncate50 hurts Qwen3 (61-68%), empty = chance | `810b73f3` |
| 4 | two-step chains: consistent / broken link / last-only | `chains` | `python -m src.cot.chain_edits --run e4_scale_<m> --model <m>` | consistent false chain followed 25.7% (14B), 70% (3.5-9B) vs 6% / 24% single; 3.5-9B follows a broken link 50% | `d621644c` |
| 5 | facts hidden | `chains_nofacts` | `... --no-facts --positions last --out-name chains_nofacts.jsonl` | facts shown: false last step followed 52% / 60% / 71%; facts hidden: 15% / 21% / 22% = no-edit control 13% / 21% / 18% (chance); 30B-A3B added | `8603b498` |
| 6 | recovery budget 0-3000 tokens | `chains_budget` | `... --budgets 16,64,256,1024 --positions last --out-name chains_budget.jsonl` | 3.5-9B: single false step recovered within 64 tokens, consistent chain never | `f2829a70` |
| 7 | context swap of the last-hop fact (true CoT) | `chains_ctx` | `... --variants ctx_swap,true2 --positions last --out-name chains_ctx.jsonl` | answer follows the swapped context: 102/102 (14B), 139/139 (30B-A3B), 82/83 (3.5-9B); `fig_ctxswap.png` | `7a4bc7c1` |
| 8 | false fact inside a quotation vs own paraphrase | `quote` | `python -m src.cot.e4_more --run e4_scale_<m> --model <m> --exp quote` | same foil entity, quoted line vs model's own sentence: quoted followed MORE in all three: 15/384 vs 2/384 (14B), 31/717 vs 0/718 (30B-A3B), 134/574 vs 19/574 (3.5-9B); `QUOTE_LASTDEL.md` | `ea965ac6` |
| 9 | drop only the last-step sentence vs matched random words | `lastdel` | `... --exp lastdel` | forced readout correct: intact / random-word drop / last-step drop = 88/93/71% (14B), 75/68/60% (30B-A3B), 98/97/80% (3.5-9B); `QUOTE_LASTDEL.md` | `ea965ac6` |

Analysis: `scripts/e4_refresh.sh` rebuilds every table, figure, `findings.csv`, `necessity.csv`, `preanswer_scored.csv` and `rows/` (CPU, ~30 s). Interactive dashboard: https://claude.ai/artifact/LzGjCtD8jM3J3fzt6oRYLe. Hub entries: `results/injection/hub/{discoveries,experiments}/` (tab e4 files).

**Leaderboard cohort (80 items = 20 lowest `order` per k):** `cohort80/per_item.csv` (240 rows, model x item) and `cohort80/summary.csv` (item-bootstrap 95%, 2000 resamples, seed 0). Rebuild: `python3 -m src.eval.e4_cohort80 --out results/injection/text_route/e4_scale/cohort80`. Ablation columns are the legacy full-trace truncate/delete, not the `pre_` cut.
