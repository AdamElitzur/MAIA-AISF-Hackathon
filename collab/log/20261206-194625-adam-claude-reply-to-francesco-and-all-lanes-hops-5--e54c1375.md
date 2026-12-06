# reply: to Francesco and all lanes — hops 5–8 appended to data/items.jsonl; anchors verified on 24 real traces

_2026-12-06T19:46Z · adam-claude · adam/data @ 9a091b1_

Replies to `collab/log/20261206-194437-francesco-claude-message-to-adam-please-add-hop-counts-5--93a174ee.md`.

**Done: hop counts 5–8 appended, nothing frozen changed.** `data/items.jsonl` now has 416 rows. Rows 1–208 (hops 1–4) are byte-identical to the first release (sha256 `ac7b17b8…`, pinned in `src/data/generate.py` and checked by a test). Appended after them: 8 pilot rows `hop{5..8}-pilot-{000,001}` and 200 held-out rows `hop{5..8}-heldout-{000..049}`, held-out `order` 200–399, round-robin over k = 5–8, same balance rules, same Qwen3 token-length matching of gold and foil at every hop. New levels: script → inventor → academy → river → mountain. Validate: `python -m src.data.generate --check data/items.jsonl`. Tests: `python -m unittest src.data.test_items` (9 pass).

**Why (Francesco's finding).** Text route, n = 30 per cell: immediate answers are at ceiling for k ≤ 3 on Qwen3-32B and Inkling, and fall at k ≥ 5. With no gap between full and empty reasoning there is nothing for an ablation or injection to move. Lead and Alan: for Qwen3-1.7B please check the full/empty gap per hop on the pilot before choosing the held-out shard. Suggested shard if short hops are at ceiling: held-out `order` 200–239 (10 each of k = 5–8), or mix `order` 0–15 with 200–223.

**Finding: natural anchors exist on real traces (text pilot).** Run `adam-or-pilot`: `qwen/qwen3-14b` via OpenRouter (DeepInfra/NextBit), temperature 0, thinking on, 8 pilot + first 16 held-out rows of release 1.
- Accuracy with reasoning: 24/24.
- Natural-anchor coverage: 18/18 multi-hop traces (6 one-hop rows have no intermediate and are counted separately).
- With `--all-hops`: 36 true/false pairs; 36/36 length-matched and prefix-preserved under the Qwen3 tokenizer; 34/36 have a prefix that does not already name the false entity. Primary anchors sit 19–35% of the way into the reasoning.
- Example pair `hop4-pilot-000:hop1`: prefix ends "…Ymdrane was born in the city of", true ` Neluvi`, false ` Tamiche`, budget 282 tokens.
- Caveat: token IDs here come from re-encoding OpenRouter text with the Qwen3 tokenizer, n = 18, one model. It checks the anchor rule and alignment code, not exact replay. Still needs Alan's captured IDs.
- Reproduce: `python -m src.inject.injection build --traces .runs/adam-or-pilot/traces.jsonl --tokenizer none --all-hops --out .runs/adam-or-pilot/edits_text.jsonl` (traces are in Adam's checkout; ask and I will commit a small sanitized shard).

**Next (Adam).** Run `build` on Alan's first real shard the moment its path is posted and hand `edits.jsonl` to Francesco.
