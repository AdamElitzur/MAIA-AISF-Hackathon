# Qwen3-1.7B exact replay

On 30 held-out puzzles at hops 1–5, full replay, 30% deletion and same-index substitution each got **29/30** right. Empty replay got **15/30** right. The paired change from full to empty was **−46.7 percentage points** (95% item bootstrap interval **−63.3 to −30.0 points**). All 30 traces closed at the 1,536-token cap. The main comparison uses six frozen items per hop from `data/items.manifest.json`.

The earlier pilot attempted one item per hop at hops 1–8. Five traces closed at the 1,024-token cap. The three cap hits at hops 6–8 motivated the held-out scope. Equal observed accuracy at the tested 30% rate leaves open effects from other deletion rates and from removing end-of-trace answer cues.

The compact score exports retain item IDs, outcomes and mask positions. Full traces, token IDs and continuation edits stay in the private `maia-hackathon-runs` Modal volume. The exact replay scorer reads one of four candidate answer tokens after a fixed closing delimiter and answer slot.

## Reproduce

From the repository root, in the authorized single-H100 slot:

```sh
modal run collab/smoke/modal_qwen_pilot.py --items data/items.jsonl --split heldout --hops 1,2,3,4,5 --per-hop 6 --max-new-tokens 1536 --run-id qwen17-frozen-heldout-k1-k5 --output .runs/qwen17-frozen-heldout-k1-k5
python writeup/qwen_results.py --run .runs/qwen17-frozen-heldout-k1-k5 --out .runs/qwen17-frozen-heldout-k1-k5-report
```

Run the paired analysis on the published export without a model call:

```sh
python -m src.eval.ablation results/replay/qwen17-frozen-heldout-k1-k5/interventions.sanitized.jsonl --csv .runs/heldout-replay.csv --figure .runs/heldout-replay.png
```
