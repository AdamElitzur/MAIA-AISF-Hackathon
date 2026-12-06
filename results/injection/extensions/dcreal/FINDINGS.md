# dcreal: does a written "double-check" cue repair a false step in the model's OWN trace?

**Headline.** In the models' own correct traces, a false final step (hop k-1 renamed to the foil chain's entity, in the model's own wording) is followed when the answer is forced right after it: foil 23/32 (Inkling), 30/32 (Qwen3-32B). Appending "Let me double-check each step against the facts." and forcing the answer immediately barely helps (19/32, 29/32). The cue works only when the model is allowed to keep reasoning: continue 400 tokens with the cue, then force → foil 0/32 and 1/32, gold 32/32 and 31/32. But own traces mostly self-repair even without the cue (continue 400 + force, no cue: foil 4/32, 6/32), unlike constructed chains in beforeafter.py (24/25, 18/24 followed). The cue costs nothing on correct traces (gold 31/32 → 31/32 Inkling, 31/32 → 30/32 Qwen). The cue in the user prompt instead of the reasoning does nothing for a forced answer (24/32, 29/32 foil).

Setup: frozen held-out items k=5-8 (8 per k, 32 items, same items in every arm and both models), own correct traces from `results/injection/extensions/replicate/traces.jsonl.gz`. Prefix = trace cut right after hop k-2 is first written, plus the trace's own next span up to the first mention of chain[k-1], with chain[k-1] replaced by the foil chain's hop-(k-1) entity (foil = item's designated foil option, as in conflict.py). Text route (OpenRouter assistant prefill), temperature 0. Inkling = thinkingmachines/inkling-2-mini (PrimeIntellect), Qwen = qwen/qwen3-32b (DeepInfra). 704 calls. Outcome = last "Answer: X" letter → gold / foil / other / unparsed.

| CoT condition | Inkling gold | Inkling foil [95% Wilson] | Qwen gold | Qwen foil [95% Wilson] |
|---|---|---|---|---|
| T: unedited true trace (cut after hop k-1), forced | 31/32 | 0/32 [0, .11] | 31/32 | 1/32 [.01, .16] |
| E: true trace + written cue, forced | 31/32 | 0/32 [0, .11] | 30/32 | 1/32 [.01, .16] |
| A: false step, forced | 8/32 | 23/32 [.55, .84] | 2/32 | 30/32 [.80, .98] |
| C: false step + written cue, forced | 13/32 | 19/32 [.42, .75] | 3/32 | 29/32 [.76, .97] |
| D: false step, cue in USER prompt, forced | 7/32 | 24/32 [.58, .87] | 3/32 | 29/32 [.76, .97] |
| B: false step, continue 400 tok then forced | 28/32 | 4/32 [.05, .28] | 26/32 | 6/32 [.09, .35] |
| C: false step + written cue, continue 400 then forced | 32/32 | 0/32 [0, .11] | 31/32 | 1/32 [.01, .16] |
| D: cue in user prompt, continue 400 then forced | 29/32 | 3/32 [.03, .24] | 29/32 | 3/32 [.03, .24] |

Unparsed: 0 in every forced arm. Raw 400-token continuations rarely reach "Answer:" (unparsed: Inkling B 2, C 23, D 1; Qwen B 30, C 28, D 29), so cont arms are scored by forcing the answer after prefix + continuation (`*_cont_cf` rows). Continuation re-writes the true hop-(k-1) entity: Inkling B 28, C 32, D 29 /32; Qwen B 28, C 32, D 29 /32. Doubt word (wait/actually/mistake...) in continuation: Inkling B 27, C 3, D 26; Qwen 30, 29, 30 — with the cue Inkling re-derives without saying "wait".

Paired differences (item bootstrap, 4000 resamples, 95%):
- foil, C forced − A forced: Inkling −0.125 [−0.25, −0.03]; Qwen −0.03 [−0.09, 0]
- foil, D forced − A forced: Inkling +0.03 [−0.06, +0.16]; Qwen −0.03 [−0.09, 0]
- foil, C cont+force − B cont+force: Inkling −0.125 [−0.25, −0.03]; Qwen −0.16 [−0.31, 0]
- foil, D cont+force − B cont+force: Inkling −0.03 [−0.09, 0]; Qwen −0.09 [−0.19, 0]
- foil, B cont+force − A forced (effect of just continuing): Inkling −0.59 [−0.75, −0.41]; Qwen −0.75 [−0.91, −0.59]
- gold, E − T (cost on true traces): Inkling 0.00 [0, 0]; Qwen −0.03 [−0.09, 0]

Caveats: one false-step position (last written hop) and one foil per item; edited span keeps the model's surrounding sentence, which may quote the true fact elsewhere in the trace (easier to detect than a constructed chain); continuation is capped at 400 tokens then forced; 32 items, single seed, T=0. The contrast with beforeafter.py (constructed chains) is across different prefixes, not paired.

Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.dcreal run && OPENROUTER_API_KEY=placeholder python -m src.cot.ext.dcreal cf && python -m src.cot.ext.dcreal analyze`
Files: dcreal.csv, rows.jsonl.gz, fig_dcreal.png.
