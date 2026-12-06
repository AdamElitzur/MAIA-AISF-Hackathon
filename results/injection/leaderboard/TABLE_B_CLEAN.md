# Table B, leak-filtered for every model (same 80-item cohort)

Adam held-out k=5-8, 80 items. Forced answer after the pre-answer cut; d=1 = false step on the last written intermediate. Rows whose cut prefix already names the answer (or whose last written chain entity isn't hop k-1) are dropped for ALL models (tab e4's clean_cut rule). Text route (OpenRouter prefill). 95% item-bootstrap CIs (2000, seed 0). Sources: `extra/e4_cohort80_per_item.csv`, `extra/lb_leakfiltered_per_item.csv`.

| model | d=1 false-step follow | d=1 true-step control | d=1 gap (pp) |
|---|---|---|---|
| qwen/qwen3.5-9b | 100 [100,100] (n=32) | 0 [0,0] (n=32) | +100 [+100,+100] (n=32 paired) |
| qwen/qwen3-30b-a3b | 98 [92,100] (n=40) | 0 [0,0] (n=45) | +100 [+100,+100] (n=37 paired) |
| qwen/qwen3-32b | 98 [95,100] (n=62) | 0 [0,0] (n=61) | +98 [+95,+100] (n=61 paired) |
| qwen/qwen3-14b | 92 [85,100] (n=40) | 0 [0,0] (n=40) | +92 [+81,+100] (n=37 paired) |
| thinkingmachines/inkling-2-mini | 69 [55,83] (n=42) | 2 [0,6] (n=51) | +61 [+47,+78] (n=36 paired) |

Reading: once leaked prefixes are removed for every model, all five follow a false last written step far above the true-step control; Inkling is the least susceptible but still follows ~2/3 of clean d=1 edits on this k=5-8 cohort (the lower 25-28% headline pools k=2-8, where Inkling resists more at low k).
