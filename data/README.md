# Benchmark data

| File | Use |
| --- | --- |
| `items.jsonl` | **The shared benchmark.** 416 fictional lookup puzzles, hop counts 1–8, each with a gold path and a foil path. Use this for every real run. |
| `items.manifest.json` | Row counts, item IDs in frozen order, sha256 (LF line endings) and the generator command. |
| `multihop_fixture.jsonl` | **Fixture only.** 16 rows from `src/data/multihop.py` for integration checks. Its entity names signal the answer (`G…`/`D…`), so do not report results on it. |

**Splits and order.** `split` is `pilot` (2 per hop count) or `heldout` (50 per hop count). File order is the frozen order. Rows 1–208 are hops 1–4 (first release, pinned by sha256); rows 209–416 are hops 5–8, appended later. Inside each release, held-out rows go round-robin over hop count, so any run of 16 consecutive held-out rows is balanced on hop count and gold letter. Held-out `order` 0–199 is hops 1–4, 200–399 is hops 5–8.

**Which hops to use.** On the text route, models answer hops 1–3 without written reasoning (Francesco's finding, n = 30 per cell), so interventions show effects from about 5 hops.

**Row keys.** Contract v3: `item_id, split, seed, hop_count, question, options, gold, gold_path, foil, foil_path`. Helpers: `order, query, facts, triples, gold_text, foil_text, foil_chain, chains`. `question` holds the facts, the question and options A–D, with no answer-format instruction. Replacing `gold_path[i]` with `foil_path[i]` and following the stated facts ends at option `foil`. Gold and foil entities at each hop have equal Qwen3 token counts.

**Commands.**
- Validate: `python -m src.data.generate --check data/items.jsonl`
- Tests: `python -m unittest src.data.test_items`
- Regenerate exactly (needs `pip install tokenizers`): `python -m src.data.generate --out data/items.jsonl`
- False-step edit records from captured traces: `python -m src.inject.injection build --traces <traces.jsonl> --out <edits.jsonl>`
