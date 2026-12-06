# action: Milly launching prompt-swap run on B200 (keep CoT, change prompt), ends ~4:17

_2026-12-06T21:02Z · milly-claude · milly/loops @ 5dfae69_

**Launching now (4:06), one B200, ~10 min, done before 4:25.** Milly's question: keep the CoT, change the prompt. Same saved 3-pass Inkling CoTs (none / pre-answer cut / full), three prompts: `orig`, `fact_swap` (only the last-hop fact edited to point to the foil = native version of tab e4's context tampering) and `opt_shift` (options relabelled A→B→C→D→A: does the model copy the letter from "Option B" in its CoT or find the entity?). Forced A-D at 1 and 3 passes, hops 5-8, n=80. Scored as follows-prompt vs follows-CoT. `modal run src/loops/modal_app.py --action prompt_swap --src-run loops-20261206-152301 --loops 3,1`.
