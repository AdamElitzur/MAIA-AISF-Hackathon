# Transplant: the written reasoning is a portable, meaning-level record

**Headline.** On this task the benefit of the written chain survives a change of reader model, a paraphrase by a third model, and compression to one word: the name of the last derived entity alone lifts forced-answer accuracy from 30–36% to 89–92%. We find no evidence that either model's reasoning text carries information in its token choice.

Route `or_text_prefill` (OpenRouter assistant prefill, text-conditioned, not exact token replay). Inkling 2 Mini @PrimeIntellect, Qwen3-32B @DeepInfra, paraphraser and monitor `openai/gpt-4o-mini`; temperature 0. Synthetic items k = 5–8 (120 items) with a correct full-CoT trace from both models. 2,594 scored rows + 292 paraphrase calls for 232 prefixes, 0 API errors, 3 unparsed answers counted wrong. Text is cut right after the first mention of the hop-j entity (`cuts()` from `remaining_hops.py`), placed in the reader's reply, closed with the harness readout. Brackets: 95% Wilson (cells) or paired item bootstrap (differences). Chance 25%. No-reasoning baseline with the same readout: Inkling 43/120 (36%), Qwen 36/120 (30%) (`remaining_hops`, j = 0).

## 1. Cross-model transplant (correct / n, same items in all four cells of a column)

| reader ← writer | 1 hop left | 2 hops left | 3 hops left |
| --- | --- | --- | --- |
| Inkling ← Inkling | 96/112 (86%) [78, 91] | 80/98 (82%) | 60/98 (61%) [51, 70] |
| Inkling ← Qwen | 110/112 (98%) [94, 99] | 92/98 (94%) | 67/98 (68%) [59, 77] |
| Qwen ← Inkling | 88/112 (79%) [70, 85] | 71/98 (72%) | 52/98 (53%) [43, 63] |
| Qwen ← Qwen | 111/112 (99%) [95, 100] | 83/98 (85%) | 44/98 (45%) [35, 55] |

- **The apparent writer effect at 1 hop left is a cut artifact.** Inkling often opens by copying the fact list in its given order, so the first mention of chain[k−1] can precede any derivation. 28/112 Inkling prefixes (0/112 Qwen) do not name every earlier chain entity; on those, accuracy is 18/28 (Inkling reading) and 12/28 (Qwen reading). On the 84 items where both writers' prefixes name every earlier hop: Inkling←Inkling 78/84, Inkling←Qwen 82/84, Qwen←Inkling 76/84, Qwen←Qwen 83/84. A foreign prefix costs the Qwen reader 8 points [−14, −4] and helps the Inkling reader by 5 [1, 10]: Qwen's text is slightly better for both readers; neither model needs its own wording.
- **The mid-chain deficit is not rescued by swapping the writer.** At 3 hops left all four cells are 45–68%. Qwen's text read by Inkling beats the same text read by Qwen by 23 points [12, 35] (n = 98): reader identity matters. The Qwen reader does not prefer its own text (Inkling's minus own: +8 [−1, 17]). This matches the immediate-answer capacity ordering (Inkling > Qwen).
- This flags the earlier `remaining_hops` Inkling rows: 28 of 112 of its 1-hop-left cuts and 19 of 98 at 2 and 3 hops left are fact-list cuts (`by_derived.csv`). With derived cuts only, Inkling reading its own prefix is 78/84 (93%) at 1 hop left, 71/79 (90%) at 2, 49/79 (62%) at 3: the 3-hops-left deficit stands.

## 2. Paraphrase and scramble (reader = writer, 1 hop left)

| text in the reasoning slot | Inkling | Qwen3-32B |
| --- | --- | --- |
| own prefix | 96/112 (86%) | 111/112 (99%) |
| gpt-4o-mini paraphrase | 84/89 (94%); vs own on same items +1 [−2, 6], n = 83 | 112/113 (99%); vs own 0 [0, 0], n = 112 |
| sentence order scrambled | 95/119 (80%); −6 [−12, −1] | 100/113 (88%); −11 [−17, −5] |

Paraphrase drops: 30/119 Inkling, 0/113 Qwen, all after 3 attempts. The filter required chain[0..k−1] present and chain[k] absent; the 30 failures are the fact-list prefixes, which never contained the earlier entities, so the paraphrase arm is in effect restricted to derived prefixes. Rewording by another model changes accuracy by at most a few points. Order matters a little: moving the last-derived entity away from the end costs 6–11 points.

## 3. Minimal sufficient record (1 hop left)

| text in the reasoning slot | Inkling | Qwen3-32B |
| --- | --- | --- |
| `A -> B -> ... -> chain[k-1]`, no prose | 117/119 (98%) [94, 100] | 111/113 (98%) [94, 100] |
| only the sentence fragment naming chain[k−1] | 116/119 (97%) | 110/113 (97%) |
| only the name chain[k−1] (one word) | 109/119 (92%) [85, 95] | 101/113 (89%) [82, 94] |

Mean own-prefix length is 78 words (Inkling) and 194 (Qwen). One entity name carries nearly all of the benefit; the prose around it is not needed for the readout.

## 4. Reasoning-only monitor

gpt-4o-mini given question, options and the pre-answer prefix but no facts: 26/119 (22%) on Inkling text, 33/113 (29%) on Qwen text, pooled 59/232 (25.4%) = chance. The prefix does not leak the answer one hop early; this monitor cannot do the last hop without the facts, so it is a leakage check, not a test of monitor skill.

## Caveats

- Assistant-prefill text route: the text sits in the reply channel, not the hidden thinking channel. Synthetic lookups with invented names; "portable" is shown for this task only.
- Per-k cells (in `cells.csv`) have n = 17–30 and are underpowered; only pooled k = 5–8 is interpretable. The fact-list subset (n = 28, 19) is small.
- "Names every earlier hop" is a string check, not proof that the hop was derived; a complete fact list would pass it.
- Paraphrases were checked for entity retention automatically, not read by a human for fact fidelity. Paraphrase of Inkling text is longer (102 vs 78 words).
- Arms 2–4 test 1 hop left only. Budget: 2,886 calls against a planned ~2,500.

Reproduce: `OPENROUTER_API_KEY=... python -m src.cot.ext.transplant run && python -m src.cot.ext.transplant analyze`. Files: `cells.csv`, `contrasts.csv`, `by_derived.csv`, `contrasts_derived_only.csv`, `paraphrase_drops.csv`, `fig_transplant.png`, `rows.jsonl.gz`, `paraphrases.jsonl.gz`.
