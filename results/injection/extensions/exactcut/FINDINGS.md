> **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. The median cut point 0.28 / 0.16 is over k=1-8. On the k=5-8 rows used in the table it is 0.24 (3 passes) and 0.14 (1 pass).

# exactcut: does a cut chain do worse than a fresh short question on an exact route?

**Headline.** No exact endpoint was reachable (the Modal URLs in collab notes are placeholders; no VLLM_* env vars), so no new exact-token calls were made. Committed exact-token rows for Inkling (native token route, thinking block) do **not** show a cut chain doing worse than no-CoT on the same long items. At 3 passes, the own thinking cut before the first answer-entity mention scores 57/80 against 20/80 for an empty thinking block, a paired difference of +0.46. Against a fresh **1-hop** question (no-CoT, 10/10 at either pass count), the cut chain does worse: 57/80 (passes=3) and 22/80 (passes=1). That fits the central result in direction, but the number of hops left after the cut is **not known** (at least 1) and the comparison is across items. The qwen32b probe with reasoning ON plus an assistant prefill did **not** continue inside the thinking channel: the reasoning field was empty in 20/20 replies and the continuation came back as visible content.

## 1. Exact route, committed rows: Inkling native exact tokens (`results/loops/native/forced_pre_rows.jsonl`, run forced-20261206-153542)
CoT conditions: **cut** = `pre_identity`, the own thinking text cut at the sentence boundary before the first mention of any option entity or answer claim (`src/loops/runner_forced.py::preanswer`), then a forced single-letter readout. **no-CoT** = `pre_empty`, an empty thinking block with the same readout. The cut position is **not** 50%. `cut_fraction` has a median of 0.16 (passes=1) and 0.28 (passes=3), with a range of 0.05 to 0.79. Hops left is therefore >=1 and unmeasured, because the traces are not committed.

| passes | condition | k=5-8 (paired, same 80 items) |
|---|---|---|
| 3 | cut (pre-answer) | 57/80 = 0.71 [0.61, 0.80] |
| 3 | no-CoT (empty thinking) | 20/80 = 0.25 [0.17, 0.35] |
| 3 | paired diff cut - noCoT | +0.46, item bootstrap 95% [0.33, 0.59] |
| 1 | cut (pre-answer) | 22/80 = 0.28 [0.19, 0.38] |
| 1 | no-CoT (empty thinking) | 20/80 = 0.25 [0.17, 0.35] |
| 1 | paired diff | +0.03 [-0.10, 0.15] |

Cross-item reference, fresh short questions with no-CoT (empty thinking), the same at either pass count: k=1 10/10 [0.72, 1.00]. k=2: 7/10 at passes=1 and 6/10 at passes=3. k=3: 2/10. k=4: 2/10. Per-k rows are in exactcut.csv, where `r_left_approx=ceil(k/2)` is only a guess and should not be read as a measured hop count.

Caveat: the no-CoT readout is degenerate. It answered **"A" on 80/80 items at k=5-8** (passes 1 and 3), so 20/80 is letter bias at chance level, not reasoning. No rows were unparsed and every status was ok.

Qwen3-1.7B exact replay (`results/replay/qwen17-frozen-heldout-k1-k5`, n=30) has only the full, delete30, underscore30 and empty arms, with no hop-aligned cut, so it cannot test the claim. For reference: full 29/30, empty 15/30.

## 2. Approximate text route probe: qwen32b on OpenRouter (provider DeepInfra), with reasoning enabled
The own correct trace is cut right after chain[k-2], leaving 2 hops, and sent as the assistant prefill. The model continues for up to 1500 tokens and the last "Answer:" is parsed. There are 20 items (k=5,6,7,8, 5 each) and the same items are used in both arms.

| arm | correct | unparsed | reasoning field non-empty |
|---|---|---|---|
| prefill + reasoning ON | 19/20 = 0.95 [0.76, 0.99] | 1 | 0/20 |
| prefill + reasoning OFF | 19/20 = 0.95 [0.76, 0.99] | 1 | 0/20 |

With reasoning on, the provider continued the prefill mid-sentence in the **visible content**, not in a thinking channel, which makes it the same route as reasoning off. Only 1/20 texts were byte-identical across the two arms. This is a continuation arm with free completion, not a forced answer, so it does not directly test the forced-cut deficit.

## What is exact, approximate, blocked
- Exact: Section 1 (Inkling native tokens). It is committed data and no new calls were made.
- Approximate: Section 2 (text prefill). Turning reasoning on does not make it exact.
- Blocked: a new exact-route hop-aligned cut. No endpoint URL or credentials were available in this shell.

Reproduce: `python -m src.cot.ext.exactcut analyze; python -m src.cot.ext.exactcut fig; OPENROUTER_API_KEY=placeholder python -m src.cot.ext.exactcut run`
