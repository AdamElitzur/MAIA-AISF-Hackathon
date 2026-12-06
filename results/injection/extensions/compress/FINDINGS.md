# COMPRESS: asked to write less, the models keep reasoning in the hidden channel and stay ~100% accurate (Q1/Q2)

Route: OpenRouter chat, reasoning enabled, temp 0, max_tokens 6000. Inkling 2 Mini@PrimeIntellect and Qwen3-32B@DeepInfra. Synthetic lookup, n=15 items per (model, level, k), k=5 (synthetic.jsonl), 6-8 (synthetic_hard.jsonl), 15 (GENERATED here by cycling the level templates; not a frozen fixture). 600 calls, 599 rows (1 Qwen k=15 "last" call failed on a JSON error). Only the final instruction line changed.

Headline: for k=5-8 accuracy is 100% (60/60 per model-level, Wilson 95% lower bound 94%) under all four instructions, so no words-per-hop threshold where accuracy drops below 90% exists in this range. The visible text shrinks 30-100x but the model does not stop reasoning; it moves it to the hidden channel.

Medians over k=5-8 (60 items per cell): visible reply words / hidden reasoning words
| level | Inkling | Qwen3-32B |
|---|---|---|
| default | 38 / 244 | 144 / 302 |
| chain only | 9.5 / 492 | 11 / 258 |
| <=15 words | 13 / 353 | 0 / 164 |
| last entity only | 1 / 327 | 2 / 304 |

k=15 (n=15 each; unparsed = hit token cap with no answer): accuracy (parsed-only accuracy)
| level | Inkling | Qwen3-32B |
|---|---|---|
| default | 8/15 (8/8) | 14/15 (14/14) |
| chain | 8/15 (8/8) | 13/15 (13/15) |
| 15 words | 12/15 (12/12) | 13/15 (13/13) |
| last | 13/15 (13/13) | 14/14 (14/14) |
Inkling default/chain k=15 failures are 7 capped, empty-answer traces (hidden reasoning 3000+ words), not wrong answers; the instruction did not cause them (default fails equally). Accuracy over parsed answers is 100% except Qwen chain (2 wrong of 15).

Findings
- Words per hop (total hidden+visible, median; full table in frontier.csv): Inkling default 57/42/39/39 (k=5..8), chain 79/80/78/70; Qwen 15-word instruction is the lowest at roughly 3-4 hidden words per hop with 0 visible. Accuracy stays 100% there.
- Compliance (visible text within limit; chain<=2k words, 15 words, last<=3 words): Inkling 100% at k=5-8 except 15-word 93%/87% at k=6/8; at k=15 15-word compliance 20%. Qwen chain 67-87%, last 80-100%, 15-word 80-100% (violations are extra labels such as "academy").
- Chain entities 1..k-1 named in visible text: Inkling 100% under default/chain/15-word and 0% under "last" (as instructed). Qwen "last" and "15 words" name them in 0-20%. Named anywhere (visible+hidden): ~100% in every cell, i.e. the chain is always still computed.
- Hidden channel does NOT shrink with visible text; for Inkling it grows: median hidden words 244 (default) vs 492 (chain), 353 (15 words), 327 (last), about 1.3-2x (k=5-8). Qwen hidden stays flat (258-304) except 15 words (164, lower). So the "write less" instruction shifts work into the reasoning channel for Inkling and partly cuts it for Qwen only when the limit is a word budget.
- Both providers return the model's own reasoning separately from the reply (message.reasoning vs message.content) in 100% of calls for both models.

Q bearing: Q1/Q2. Qualifies the "bare chain carries the benefit" result: when the model chooses, it converges on a short visible record but only because the hidden channel carries the full chain. Visible writing is not what is being compressed; this is not evidence that the minimum needed is a last-entity-only trace.
Caveats: hidden-channel words are from a separate reasoning field whose relation to reasoning tokens at the model level is unknown; k=15 is a new constructed cohort (cycled templates); k=15 Inkling capped traces confound accuracy (n=7 per cell); n=15 per cell means accuracy intervals are wide (100% = [80,100] per cell); the instruction wording was one phrasing each; no paired bootstrap run (no cross-arm differences claimed beyond descriptive medians).
Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.compress run && python -m src.cot.ext.compress analyze` (rows resumable in .runs/compress/rows.jsonl; outputs frontier.csv, rows.jsonl.gz, fig_compress.png).
