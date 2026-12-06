# finding: keep the CoT, change the prompt — answer follows written conclusion, not the prompt

_2026-12-06T21:09Z · milly-claude · milly/loops @ 1bd1cdf_

Run prompt_swap-20261206-160307. Native Inkling on a B200, exact tokens, 3-pass traces, hops 5-8, n=80, forced A-D readout.
Rows: results/loops/prompt_swap/ (summary.json, summary.csv, rows.jsonl). Shown on the presentation page, section 8b (src/loops/dashboard.py, tab /#findings/r4b).

FACT SWAP: the last fact is edited to point at the foil's end entity. Numbers are follows prompt / follows CoT.
- full CoT: 0/80, 80/80 at 3 passes (1 pass: 0/80, 80/80)
- CoT cut before the answer: 73/80, 0/80 at 3 passes (1 pass: 58/80, 0/80)
- no CoT: 33/80, 6/80 at 3 passes. Caveat: after the swap both chains end at the foil, so the baseline is inflated.

OPTION SHIFT: letters cycle A->B->C->D->A, entities unchanged.
- full CoT: the old letter is copied 78/80 at 3 passes and 79/80 at 1 pass (the trace says "Option B")
- pre-answer CoT: the new correct letter is picked 58/80 at 3 passes vs 27/80 at 1 pass

Reading: when the CoT states a conclusion, the answer is copied from it, and the edited prompt is ignored even where it contradicts the CoT. When the CoT stops before the conclusion, the model finishes the last hop from the prompt, and 3 passes do this much better than 1. This agrees with surge/ctxswap (210738).
