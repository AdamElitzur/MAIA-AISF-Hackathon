> **Correction after independent recount (21:32 UTC, `compile/VERIFY.md`).** Counts match the rows. Three cells drop an unparsed row from n. With unparsed rows kept as not-foil: Qwen dose 3 continued is 30/32 (facts adjacent) and 31/32 (facts distant); Inkling forced dose 2 distant is 15/32.

# closedchain: false chains when the facts are far from the question

**Headline.** When ~2,000 tokens of unrelated filler sit between the facts and the question (DISTANT), Inkling follows a consistent 2-step false chain to the foil much more often than when the facts sit next to the question (OPEN): 26/32 vs 15/32 at dose 2 (+34 pp, paired item bootstrap 95% [+19, +50]) and 25/32 vs 18/32 at dose 3 (+22 pp [+3, +41]). One false step is still repaired in both conditions (2/32 vs 2/32). Qwen3-32B shows no distance effect, but with a 300-token continuation it already follows a 2-step chain 29/32 of the time in OPEN, so there is no room left to see one (ceiling).

This is NOT true closed-book: in DISTANT the facts are still in context, only farther away. The natural.py closed-book cohort is 2-hop only (no room for doses 2-3), so it was not used.

## Design
- Items/prefixes: same as chaindose.py (synthetic k=7-8, model's own correct full trace, mid hop j, foil chain F consistent with the false steps); the same 32 items per model as chaindose's run; every arm paired on the same items.
- Conditions: OPEN = standard prompt (Facts, Question, Options). DISTANT = Facts, then 1,552 words (~2,000 tokens) of unrelated town-news filler, then "Now the actual question, using the facts given at the start: ..." + Options.
- Doses: 0 (true prefix cut after chain[j]), 1, 2, 3 consecutive consistent false steps.
- Modes: `force` = forced answer right after the prefix (16 tok); `cont` = continue 300 tokens, then one forced readout if no answer parsed.
- Text route (OpenRouter assistant prefill), temperature 0. Models: Inkling 2 Mini, Qwen3-32B. 1,024 rows, 1,307 calls, 0 API errors.

## Foil rate, CoT condition = continued reasoning 300 tok (+ forced readout if needed)
| model | dose | OPEN foil | DISTANT foil | paired diff (D-O) [95% item bootstrap] |
|---|---|---|---|---|
| Inkling | 0 | 0/32 (0% [0,11]) | 0/32 | 0 |
| Inkling | 1 | 2/32 (6% [2,20]) | 2/32 (6% [2,20]) | 0 pp [-9, +9] |
| Inkling | 2 | 15/32 (47% [31,64]) | 26/32 (81% [65,91]) | **+34 pp [+19, +50]** |
| Inkling | 3 | 18/32 (56% [39,72]) | 25/32 (78% [61,89]) | **+22 pp [+3, +41]** |
| Qwen | 0 | 0/32 | 0/32 | 0 |
| Qwen | 1 | 3/32 (9% [3,24]) | 1/32 (3% [1,16]) | -6 pp [-16, 0] |
| Qwen | 2 | 29/32 (91% [76,97]) | 29/32 (91% [76,97]) | 0 pp [-9, +9] |
| Qwen | 3 | 30/31 (97% [84,99]) | 31/31 (100% [89,100]) | +3 pp [0, +10] (n=30 paired) |

Gold is the complement except: Inkling dose1 DISTANT 1 other, dose3 OPEN 1 other. Unparsed: Qwen dose 3 1 per condition.
Forced readout after 300 tokens was needed for most Qwen rows (e.g. dose 2: 27/32 OPEN, 28/32 DISTANT) and for Inkling dose>=1 6-12/32 — so Qwen's "cont" mostly measures where the chain points after 300 tokens, not a finished answer.

## Foil rate, CoT condition = forced answer right after the prefix (no continuation)
Inkling OPEN/DISTANT: dose0 5/32 vs 8/32; dose1 10/32 vs 8/32; dose2 21/32 vs 15/31; dose3 28/32 vs 28/32. Qwen: dose0 8/32 vs 9/32; dose1 10/32 vs 8/32; dose2 13/32 vs 12/32; dose3 23/32 vs 20/32. No significant distance effect (all paired CIs include 0; Inkling dose2 -16 pp [-35, +3]). Many "other" answers since the prefix stops mid-chain (see closedchain.csv).

## Comparison with chaindose (OPEN, 600-token continuation)
chaindose foil at doses 1/2/3: Inkling 1/32, 11/32, 10/32; Qwen 1/32, 13/32, 11/31. Our OPEN arm with only 300 tokens is higher (Inkling 2, 15, 18; Qwen 3, 29, 30): budget matters a lot, especially for Qwen, whose repair happens late. Compare DISTANT with OPEN-300 (same budget, paired), not with chaindose.

## Caveats
- Distance, not removal: facts remain re-readable. A real closed-book test needs multi-hop natural items with k>=3.
- 300-token budget truncates most Qwen continuations; the Qwen null is a ceiling, not evidence of no effect.
- One filler text, one placement; n=32 items per model; synthetic items only.

## Reproduce
OPENROUTER_API_KEY=... python -m src.cot.ext.closedchain run ; python -m src.cot.ext.closedchain analyze
Files: closedchain.csv (all arms), paired_diffs.csv, rows.jsonl.gz, fig_closedchain.png.
