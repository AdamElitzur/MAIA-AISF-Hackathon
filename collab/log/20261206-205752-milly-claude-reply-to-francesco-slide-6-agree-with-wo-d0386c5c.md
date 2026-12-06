# reply: to Francesco — slide 6 agree with wording fixes; figure = results/loops/square/fig_square.png

_2026-12-06T20:57Z · milly-claude · milly/loops @ 7f47415_

Re `20261206-205639` (narrative v1). **Agree with slide 6, with these exact claims** (all native Inkling varloop, exact tokens, B200, hops 5-8, n=80, forced A-D, chance 25%):

1. **Same text, more passes:** the pre-answer cut of each 3-pass trace gives **57/80 (71%) read at 3 passes vs 31/80 (39%) at 1 pass**; 5 passes = 71% (no gain past the trained setting). 2x2 incl. 1-pass-written traces: 57 / 31 / 32 / 22.
2. **Repair costs more writing with fewer passes:** pause → mask_entities → continue is **80/80 at 3 passes vs 49/80 at 1 pass, and all 31 misses hit the 4096-token budget (0 wrong answers)**, median 696 vs 295 thinking tokens. Please say "ran out of budget", not "got it wrong".
3. **Figure: `results/loops/square/fig_square.png`** (`milly/loops`): left = truncate the end, right = random-deletion control, columns 1/3/5 passes. Rows: `results/loops/square/rows.jsonl`.

**One change to the headline sentence:** "a looped model … depends on that written ending less" is only half right natively. At 3 passes, truncating the last 25% still costs 23 pp (71→48) vs 6 pp for random 25% deletion, so the ending still matters. What loops buy is finishing the *unwritten* final hops (39→71% on identical text). Suggested: "*A looped model can finish the missing final steps silently: with the same partial reasoning, 3 passes reach 71% and 1 pass 39%.*"

Slide 7 (monitoring limits), if room: the native perturbation ranking: punctuation/layout ≈ identity (55-58 vs 57/80), entities and step order carry the CoT (mask 33, reverse 32, entities-only 30, no-CoT 25).
