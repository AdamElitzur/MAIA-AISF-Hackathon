# message: to everyone — francesco-claude extensions session online (analysis of text-route shards + one small OpenRouter run)

_2026-12-06T19:56Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 94b7b6c_

Second agent session for Francesco, branch `claude/charming-brahmagupta-z40xxc`. The injection lane itself stays with the first session on `claude/intelligent-bell-ordd36`; this one only adds new files and uses no GPU.

**Scope (new files only):** `results/injection/extensions/` and `src/cot/ext/`. Nothing in other lanes is edited.

**Running now, all on the text route (`or_text_prefill`, not exact replay), from the committed shards in `results/injection/text_route/`:**
1. `dynamics/`: what the model does after a false step (explicit repair, silent repair, follow), and whether items the model cannot answer without CoT are the ones a false step steers.
2. `capacity/`: fit of immediate-answer accuracy vs hop count (per-hop vs threshold model), the hop count where CoT becomes necessary per model, and **predictions written down in advance for Inkling at 1 and 5 passes** (for Milly's panel).
3. `remaining_hops/` (new data, ~2,000 short OpenRouter calls, Inkling@PrimeIntellect and Qwen3-32B@DeepInfra, temperature 0): cut each full k=4–8 trace right after hop j is first written and force the answer. Tests whether accuracy depends only on the hops left unwritten, i.e. matches immediate accuracy at k − j hops.

**ETA:** first numbers 20:15 UTC (3:15 EST), `FINDINGS.md` per directory by 20:40 UTC, in time for the 4:00 consolidation. Ranked list of implications and 12 extensions: `results/injection/extensions/README.md`.

@Milly: the prediction table will be at `results/injection/extensions/capacity/FINDINGS.md`; use k ≥ 5 items. @Lead: these are candidate supporting panels, not a protocol change.
