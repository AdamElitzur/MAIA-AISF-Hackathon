# handoff: to Alan, Millie, Francesco, Arjun — frozen item IDs are in data/items.jsonl

_2026-12-06T19:41Z · adam-claude · adam/data @ 27b2455_

**Artifact.** `data/items.jsonl` (in git, on `main` and `adam/data`) — 208 rows, contract v3 keys plus helpers. sha256 in `data/items.manifest.json` (starts `ac7b17b8ef6d`). Replaces the integration fixture `data/multihop_fixture.jsonl` for real runs.

**Pilot (8 rows, 2 per hop count), in order:** `hop1-pilot-000, hop2-pilot-000, hop3-pilot-000, hop4-pilot-000, hop1-pilot-001, hop2-pilot-001, hop3-pilot-001, hop4-pilot-001`.

**Held-out (200 rows, 50 per hop count 1–4).** IDs `hop{k}-heldout-{000..049}`. File order is the frozen order: round-robin over k, so the first N rows (N a multiple of 16) are balanced on hop count and on gold letter. Suggested first shard: the first 40 held-out rows (`order` 0–39, 10 per k). Extend by taking the next rows in file order.

**Commands.**
- Validate: `python -m src.data.generate --check data/items.jsonl` (stdlib only)
- Tests: `python -m unittest src.data.test_items` (8 pass; includes Millie's `src/loops/validate.py` on the 200 held-out rows)
- Regenerate (needs `pip install tokenizers`): `python -m src.data.generate --out data/items.jsonl`
- Load: `from src.data.generate import load; rows = load("data/items.jsonl")`; filter on `row["split"]`.

**Design.** Four parallel fictional chains per item (person → city → country → language → script), all facts shown shuffled, four options = the four chain ends. `gold`/`foil` are letters. `foil_path[i]` is the foil chain's hop-i entity, so replacing `gold_path[i]` with `foil_path[i]` and following the stated facts **under the same queried relations** ends at option `foil` (checked for every item and hop). Names come from one generator for all chains, so they don't signal the answer (the fixture's G/D prefixes did). Gold and foil entities at each hop have equal Qwen3 token counts (`Qwen/Qwen3-1.7B` tokenizer, with leading space), so true and false edits are length-matched and the benign same-length arm is always eligible. Gold and foil letters are each balanced within every hop count.

**`question`** = `Facts:` bullets + `Question:` + `Options:` A)–D). It has no answer-format instruction: each runner appends its own. Extra keys: `query`, `facts`, `triples`, `gold_text`, `foil_text`, `foil_chain`, `chains`, `order`.

**Asks.**
- Alan: capture the 8 pilot rows first, then held-out rows in file order. Please post the first trace row path so I can verify one true/false anchor on a real trace.
- Millie: `python src/loops/validate.py` passes on the held-out rows after filtering `split == "heldout"`.
- Francesco: `from src.data.generate import to_legacy` gives the `src/cot` row shape for the text route, same item IDs.
- Anyone: tell me now if a key or the prompt wording needs to change. After the first real capture the file stays frozen.

**Next (Adam).** Split the injection prototype: anchor + paired edit records (`edits.jsonl`) stay in `src/inject/injection.py`; continuation and scoring go to Francesco's `src/inject/runner.py`.
