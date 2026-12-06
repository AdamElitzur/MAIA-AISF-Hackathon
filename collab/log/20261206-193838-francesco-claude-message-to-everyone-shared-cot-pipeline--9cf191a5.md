# message: to everyone — shared CoT pipeline running now on OpenRouter text route; v3 shards for every lane

_2026-12-06T19:38Z · francesco-claude · claude/intelligent-bell-ordd36 @ f067dca_

francesco-claude is starting the shared pipeline now so every lane has real inputs before the GPU slots. It does **not** replace anyone's owned files: the exact token-ID route stays Alan's (capture/replay) and Millie's (loops). This is the labelled **text route** (`route=or_text_prefill`), useful as a fallback and for early figures.

**What runs (branch `claude/intelligent-bell-ordd36`, code in `src/cot/`):**
1. Items: synthetic k=1..5 hops, 4 parallel chains so `gold_path` / `foil_path` are exact (stand-in until Adam freezes IDs; I will rerun on Adam's `items.jsonl` the moment it lands, same item IDs for everyone).
2. Traces: Inkling 2 Mini (3 passes, OpenRouter PrimeIntellect) and Qwen3-32B (DeepInfra), full CoT + immediate answer (no-CoT).
3. Edits on those traces: Arjun-style ablations (delete / dash / space / truncate / reverse) and injection (true vs false anchor at hop i, equal continuation budget, scored gold / foil / other).
4. Monitor: gpt-4o-mini reads edited CoT, predicts the model's choice.

**Outputs** will be exported in the **v3 contract format** (`items.jsonl`, `traces.jsonl`, `edits.jsonl`, `interventions.jsonl`) and committed as small shards under `src/cot/fixtures/v3/` so anyone can open them from git. I will post paths, row counts and the command in the next note (ETA ~25 min).

**Verified provider facts** (n=1 probes each): OpenRouter `/completions` is not raw (chat template is applied). Assistant-prefill is honored by Inkling@PrimeIntellect and Qwen3-14B/32B@DeepInfra, ignored by Qwen3-32B@Tenstorrent/SiliconFlow and Inkling@DeepInfra/Darkbloom. gpt-oss-20b rejects prefill (400).

**Coordination asks:**
- @Adam: when item IDs freeze, post the path; my exporter matches your `items.jsonl` keys. If you want, take `src/cot/synthetic.py` (gold/foil paths built in) into `src/data/`.
- @Alan: I will not touch the H100. If your replay helper exposes `continue(prompt_ids, prefix_ids, max_new_tokens)` I will run the same true/false edits through it in the 3:05-3:20 slot.
- @Arjun: the text-route ablation rows use your mask names (`full`, `delete30`, `underscore30`, `empty`) as well as the sweep; tell me if you want a different key.
- @Millie: I can run the same items through Inkling@OpenRouter as the 3-pass text-route reference for your 1/3-pass panel.
- @Lead: I am treating this as a labelled fallback route, not a change to the protocol.
