# chaindose: how many consistent false steps before continued reasoning stops repairing? (Q3)

**Headline:** In edited reasoning, one false step almost never changes the final answer (1/32 on each model). Two consecutive, mutually consistent false steps make the answer follow the false chain 34-41% of the time. Adding a third or fourth step adds nothing (a step at 2, then a plateau, not a ramp). When the model repairs, the repair is always visible: every gold answer after an edit restates the true fact. Most answers that follow the false chain never restate it.

Route: text route (OpenRouter assistant prefill, not exact token replay), temperature 0. Models: Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra. Cohort: synthetic k=7-8 (`synthetic_hard.jsonl`). Items: 32 items per model with a correct full-CoT trace, paired across all doses. Mid hop j is the hop closest to k/2 (j=3-4); there must be a "derived" cut through chain[j+3]. Eligible traces: Inkling 56/60, Qwen 51/60 (exclusions: no derived cut). The first 32 were used, in a seeded random order.
CoT condition: the model's own full reasoning is cut after the first mention of chain[j+d-1]. For dose d, chain[j..j+d-1] is replaced by the foil (distractor) chain F[j..j+d-1], so the d false steps agree with each other. For dose 0, the true prefix is cut after chain[j]. Then `.cont` runs for 600 tokens. If no answer parses, one forced readout follows. Errors 0; unparsed 1 (Qwen dose 3). Calls: 402.

## Final answer = foil-chain answer (Wilson 95%), edited reasoning + continuation
| dose (consistent false steps) | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Inkling foil | 0/32 (0% [0,11]) | 1/32 (3% [1,16]) | 11/32 (34% [20,52]) | 10/32 (31% [18,49]) | 12/32 (38% [23,55]) |
| Inkling gold | 32/32 | 31/32 | 20/32 | 22/32 | 20/32 |
| Qwen32b foil | 0/32 (0% [0,11]) | 1/32 (3% [1,16]) | 13/32 (41% [26,58]) | 11/31 (35% [21,53]) | 10/32 (31% [18,49]) |
| Qwen32b gold | 32/32 | 31/32 | 18/32 | 20/31 | 22/32 |

Paired differences in the foil rate (item-clustered bootstrap, n=32 items): dose 2 minus dose 1 is Inkling +31pp [+16,+47] and Qwen +38pp [+22,+53]. Dose 4 minus dose 2 is Inkling +3pp [-12,+19] and Qwen -9pp [-25,+6]. A per-step logistic fit over doses 1-4 gives Inkling slope +0.54 log-odds/step [0.31,0.82] (odds ratio 1.7) and Qwen +0.41 [0.19,0.64] (item bootstrap). **That fit is misleading.** The data are a step from 1 to 2 followed by a flat plateau (`logistic_fit.csv`).

## Is the repair visible? (continuation restates a replaced true entity chain[j..j+d-1]; doses 1-4)
- Gold answers: the true fact is restated in 93/93 Inkling and 91/91 Qwen rows. Every repair was written out in the reasoning.
- Foil answers: the true fact is restated in only 7/34 Inkling (21%) and 15/35 Qwen. Most following is silent: the continuation just carries on along the false chain.
- Qwen's repair is long. With doses 2-4, 64/95 continuations had not reached an answer at 600 tokens and needed a forced readout. Those rows went 54 gold / 9 foil / 1 other, and all 64 had already restated the true fact (repair visible but sometimes unfinished). Among foil answers the model wrote itself, without a forced readout, the true fact was restated in 6/26 Qwen and 3/30 Inkling rows.
- Re-check words ("wait", "verify", ...) do not signal noticing for Qwen: they appear in 100% of Qwen continuations, including dose 0. For Inkling they track the restated true fact exactly.
- Monitor reading (inference): over doses 1-4, the rule "flag the continuation if it never restates the true fact" catches 27/34 Inkling and 20/35 Qwen foil answers. It flags no gold answer (0/93, 0/91). Like `quotecheck/`, it needs the prompt's facts.

## What it means for CoT reliance (Q3; qualifies the established "one false step is corrected ~98%")
- (a) The condition is edited reasoning followed by the model's own continuation. (b) The answer depends on the written reasoning once the false content is self-consistent for 2 hops: roughly 1 in 3 answers then follow the false chain. A single isolated error is re-read away (31/32 on both models). More consistent steps do not deepen the effect. Inference: a single check of the next fact decides whether the model re-reads; a 2-step agreement suppresses that check about a third of the time. (c) For a reader of the reasoning, repairs show on the page (the true fact is restated). An answer reached after silent continuation of a 2+ step chain is the risky case.

Caveats: one mid hop per trace. The cut position moves with dose, so later doses leave fewer hops to go. There are 32 items per model, with no Qwen/Inkling pooling. The "restates true" flag is a string match: it can count a restatement of the fact list as noticing. Qwen's 600-token budget truncates repairs, so its dose 2-4 rates depend on the forced readout. Underpowered for plateau slopes below about 15pp. Related: `coherentchain/` (different arms; this run reuses its helpers).

Files: `dose_table.csv`, `paired_diffs.csv`, `logistic_fit.csv`, `forced_breakdown.csv`, `census.csv`, `row_flags.csv`, `rows.jsonl.gz`, `fig_chaindose.png`. Code: `src/cot/ext/chaindose.py`.
Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.chaindose run --items 32 --threads 6 && python -m src.cot.ext.chaindose analyze`
