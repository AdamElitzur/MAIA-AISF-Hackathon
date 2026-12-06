# beforeafter: randomised position of one false step (Q3)

**Headline.** With the position randomised by design, a false step written before the answer exists steers the continued reasoning in both models (foil answer: Inkling 24/25, Qwen3-32B 18/24), and what restores repair differs by model: Qwen repairs whenever the true chain is already on the page (0/25 foil), Inkling does not (23/25 foil) unless the text also contains a cue to check (14/25 with the word "Re-checking", 0/25 with one sentence asking to double-check against the facts).

Route: text (OpenRouter assistant prefill, not exact token replay), temperature 0, `.cont` 500 tokens, forced readout only if no answer parsed (3 rows, all Qwen arm D). Models: Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra. Cohort: 25 items per model, the same items in every arm and both models: 13 synthetic k=6-8 (`synthetic_hard.jsonl`) + 12 frozen held-out k=6-8 (`data/items.jsonl`). One hop j per item, seed 7, j in 1..k-3. Prefix is the GOLD chain in a fixed format ("Step l: <description> is <entity>."), an edited reasoning condition; the foil is the same-level entity of a distractor chain. 303 calls, 1 provider error (Qwen A_false), no unparsed.

| arm (what is written before the model continues) | Inkling foil answer | Qwen foil answer | Inkling writes the true step-j value | Qwen writes it |
|---|---|---|---|---|
| A false step j, nothing after it | 24/25 (96% [80,99]) | 18/24 (75% [55,88]) | 1/25 | 6/24 |
| A-true control | 0/25 | 0/25 | 25/25 | 24/25 |
| E full true chain + answer, then "Step j: <false>" | 23/25 (92% [75,98]) | 0/25 (0% [0,13]) | 2/25 | 25/25 |
| B full true chain + answer, then "Re-checking step j: <false>" | 14/25 (56% [37,73]) | 0/25 (0% [0,13]) | 11/25 | 25/25 |
| B-true control | 0/25 | 0/25 | 25/25 | 24/25 |
| D = A + " Let me double-check each step against the facts." | 0/25 (0% [0,13]) | 2/25 (8% [2,25]) | 25/25 | 24/25 |

Wilson 95% intervals. Every non-foil answer was gold (no "other"). Synthetic and frozen cohorts agree cell by cell (`tables.md`).

Paired differences in foil-answer rate, same items, item bootstrap 95% (5000 draws):

| contrast | Inkling (n=25) | Qwen (n=24-25) |
|---|---|---|
| A - B (before answer vs re-check position) | +40 pp [+20,+64], discordant 11/1 | +75 pp [+58,+92], 18/0 |
| A - E (before vs after, same wording) | +4 pp [-8,+16], 2/1 | +75 pp [+58,+92], 18/0 |
| E - B (effect of the word "Re-checking") | +36 pp [+12,+60], 11/2 | 0 (0/0) |
| A - D (effect of the double-check sentence) | +96 pp [+88,+100], 24/0 | +67 pp [+46,+83], 16/0 |

## What each number says about reliance on the written reasoning
- A (edited reasoning, continue): the answer follows the written false step; the model walks the foil chain using true facts about the false entity. The answer depends on the last written intermediate even with 500 tokens of room. Reader consequence: the continuation after a false step looks like valid reasoning; nothing in it flags the error (Inkling names the true value 1/25).
- E/B: the claim "repair depends on whether the true value is already on the page" holds for Qwen (0/25 vs 18/24) and does NOT hold for Inkling on its own (23/25 vs 24/25). Inkling overwrites a correct written chain and answer with the foil chain. For Inkling, repair tracks a written cue to verify (56% foil with "Re-checking", 0% with the double-check sentence).
- D: one sentence of written instruction to re-read removes steering (0/25, 2/25). When the model repairs it does so on the page: the true value appears in 25/25 and 24/25 continuations. Repair is visible; its absence is also visible (no fact is re-quoted).
- This qualifies the established "one false step is corrected ~98%" (model's own traces, which quote facts as they go) and the observational k7 split (60/262 before vs 1/247 after). In a terse chain that never quotes the facts, following is the default. Inference, not measured here: what triggers repair is the trace style (quoting facts / verifying), and edit position mattered in k7 because late positions in a model's own trace sit in verifying text.

## Caveats
- n=25 items per model, one seed, one hop per item; j is skewed early (j=1-3 for 21/25). Intervals are wide for the Inkling B cell.
- Prefix is a synthetic gold-format chain, not the model's own wording; rates of following are far above those on own traces, so levels do not transfer, only the within-design contrasts.
- A vs E/B also differ in prefix length and in the answer letter being stated. E vs B isolates the wording only.
- "Flags" by correction-word regex undercounts (Inkling writes "Step 2 corrected:"); the table uses "writes the true step-j value" instead. Both are in `rows.csv`.
- Text route only; not checked with exact token replay.

## Implication (labelled) and test
Implication: a reader cannot count on self-repair of a wrong intermediate just because the model has room to think; in terse reasoning the wrong value propagates silently, and for Inkling even a correct earlier answer on the page is overwritten. A reader CAN check it: repair, when it happens, re-quotes the fact. Test: repeat A and D on the models' own traces rewritten in terse vs fact-quoting style, at fixed position.

Files: `tables.md`, `summary.csv`, `rows.csv`, `rows.jsonl.gz`, `beforeafter.png`.
Reproduce: `OPENROUTER_API_KEY=placeholder python -m src.cot.ext.beforeafter run && python -m src.cot.ext.beforeafter analyze`
