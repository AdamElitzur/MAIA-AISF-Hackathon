# filler: extra tokens vs content of reasoning (Q1/Q2)
Headline: a forced answer is high only when the prefix is the model's OWN derivation; equal-length filler, another item's reasoning, or restated facts give no more than empty (Qwen) or little more (Inkling), so the content of the written reasoning, not extra tokens, carries the answer.

Route: text-route prefill (not exact replay), temperature 0, forced readout `.force`. Cohort: synthetic k=5-8, 9 items per k (first 9 by id with a correct full trace whose derived cuts exist), n=36 items per model, same items in every condition. Models: Inkling 2 Mini@PrimeIntellect (3 passes), Qwen3-32B@DeepInfra. Wilson 95% for levels; item-clustered bootstrap (2000) for paired differences. 432 calls, 0 errors; unparsed: Inkling filler 3/36 (scored wrong), others 0.

Conditions (all forced answer after the prefix, equal word count n_words = own prefix length): own_pre = own full-CoT cut right after chain[k-1] first named (no chain[k]); own_ctrl = same cut after chain[k] (positive control); filler = "Let me think." repeated; wrong_item = prefix of another item's own cut, same model and k, truncated; facts = item's facts verbatim in order (cycled/truncated); empty = no reasoning.

| model | own_pre | own_ctrl | filler | wrong_item | facts | empty |
|---|---|---|---|---|---|---|
| Inkling | 32/36 .89 [.75,.96] | 34/36 .94 | 20/36 .56 [.40,.71] | 14/36 .39 [.25,.55] | 18/36 .50 | 16/36 .44 [.30,.60] |
| Qwen32b | 36/36 1.0 [.90,1] | 36/36 1.0 | 10/36 .28 [.16,.44] | 6/36 .17 [.08,.32] | 9/36 .25 | 9/36 .25 [.14,.41] |

Paired differences (accuracy A minus B, 95% CI):
| A-B | Inkling | Qwen32b |
|---|---|---|
| own_pre - empty | +.44 [.25,.61] | +.75 [.61,.89] |
| filler - empty | +.11 [-.03,.28] | +.03 [-.06,.11] |
| facts - empty | +.06 [-.08,.22] | 0 [-.11,.11] |
| wrong_item - empty | -.06 [-.17,.03] | -.08 [-.22,.06] |
| own_pre - filler | +.33 [.14,.53] | +.72 [.58,.86] |
| own_pre - wrong_item | +.50 [.31,.67] | +.83 [.69,.94] |

Reading (CoT lens):
- Written own reasoning (cut, answer-free but naming the penultimate entity): answer recovered, 89%/100%. Filler, wrong-item reasoning, restated facts: Qwen at chance, indistinguishable from no reasoning. So for Qwen extra tokens buy nothing; the answer depends on the content of the written chain.
- Inkling: filler is +11 points over empty (CI includes 0; point estimate suggests a small token-count effect from its internal passes, underpowered, 3 unparsed excluded as wrong). Wrong-item reasoning is not better than empty.
- Monitor consequence: a reader can trust that the reasoning text, when the answer is right after a cut, is doing the work; padding does not explain it. Caveat: own_pre names chain[k-1], one hop from the answer, so it is mostly "the last entity written", consistent with the established last-entity result; this test does not separate that from deeper derivation.
Caveats: n=36 items/model (9 per k, not stratified analysis by k); empty here is a fresh forced call, not immediate-answer trace; wrong_item donors are drawn from the same 9 items per (model,k); facts condition may be shorter than the fact list (cycled/truncated).
Files: results.csv, rows.jsonl.gz, fig_filler.png. Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.filler run --per-k 9 && python -m src.cot.ext.filler analyze`
