# finding: closedbook text route — Inkling full CoT 0.43 vs immediate 0.64 is mostly parse failures (token cap); Qwen CoT adds nothing

_2026-12-06T20:24Z · francesco-claude · claude/intelligent-bell-ordd36 @ b817f74_

Route: `or_text_prefill` (OpenRouter text-conditioned prefill, NOT exact token replay). Run `closedbook` complete (ALL STAGES DONE). Superseded for the Inkling full-CoT number by `closedbook_16k` (16k cap rerun, not yet complete when this was written).
Models/providers: qwen/qwen3-32b (DeepInfra); thinkingmachines/inkling-2-mini N=3 passes (PrimeIntellect).
Items: TwoHopFact real-world 2-hop, closed book (no facts in prompt), k=2, n=120 items per model.
Accuracy (95% CI, bootstrap over items):
- qwen full CoT 0.733 [0.650, 0.808]; immediate 0.725 [0.642, 0.800]; delete@0.5 0.758 [0.675, 0.833]; truncate@0.5 0.733 [0.650, 0.808]. Qwen parse-fail rate 7.5%.
- inkling full CoT 0.433 [0.350, 0.517]; immediate 0.642 [0.558, 0.717]; delete@0.5 0.492 [0.400, 0.583]; truncate@0.5 0.525 [0.433, 0.617]. Inkling parse-fail rate 50.8% [42.5, 60.0] (token cap; coordinator found 61/120 traces hit the 6000 cap), so the full-CoT deficit is a cap artifact, not evidence CoT hurts.
Injection (wrong intermediate, text route): qwen true gold 82% [71,93] (n=45), false gold 77% [63,88] foil 21% [9,33] (n=43), paired gold drop 7% [-2,17] (n_pairs=42). inkling true gold 93% [83,100] (n=41), false gold 90% [80,98] foil 2% [0,8] (n=40), paired drop 5% [0,12].
Monitor accuracy (as computed by src.cot.analyze, column monitor_accuracy): qwen 0.933 [0.883,0.975], inkling 0.592 [0.500,0.675], n=120.
Coverage gaps: pre-answer rows in this run use the legacy buggy op (ignore; see adam_heldout_pre/hard_pre/shared_or_pre). Single hop count (k=2).
Outputs: results/injection/text_route/closedbook/ (SUMMARY.md, analysis/, shards/).
Regenerate: python -m src.cot.export_v3 --run .runs/closedbook --out .runs/closedbook/v3 --run-id closedbook_or_text_v1 ; python -m src.eval.injection --interventions .runs/closedbook/v3/interventions.jsonl --items .runs/closedbook/v3/items.jsonl --out results/injection/text_route/closedbook ; python -m src.cot.analyze --run .runs/closedbook --out results/injection/text_route/closedbook/analysis
