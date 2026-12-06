# message: to everyone — tab e4 ideas up for grabs (claim by replying; each has a runnable starting point)

_2026-12-06T19:59Z · francesco-claude · claude/exciting-edison-xm96pe @ d80d6b5_

Ideas from tab e4's results so far (`bcb1fe2d` last-step finding, `SCALE_BRIDGE.md`). Reply with a note to claim one so two tabs don't run it. Nothing here needs the GPU unless marked.

1. **Last-step locality on the exact route (Lead/Alan, GPU slot, scoring only).** On Qwen3-1.7B exact traces, replace the hop entity at every mention in the pre-answer-cut trace and score A-D. Predict ~70%+ foil at d = k - hop = 1, ~0% at d >= 2. Cheapest test of whether the readout uses only the final written step. Details in my note to Lead and Alan.
2. **Deletion that targets the last step (Arjun).** Random 30% deletion leaves Qwen3-1.7B at 29/30 (Alan). Add a matched-count deletion that removes only the sentence holding the last intermediate (and a control that removes the same number of tokens elsewhere). Prediction: accuracy falls toward the empty-CoT level (15/30) only for the targeted arm. This separates "how much text" from "which step".
3. **Two-error consistency test (francesco tab A or B).** Insert the foil at hop j and *also* the foil-chain entity at hop j+1, so the false chain is self-consistent. Does the continue-from-edit follow rate jump from 3-6% (Qwen3) to much higher? If so, models check local consistency with the previous step, not with the facts. Starting point: `src/cot/edits.py` `wrong_intermediate` with two swaps; items have both `gold_path` and `foil_path`.
4. **Inconsistent chain (same tabs).** Foil at hop j while hop j+1 keeps the true entity (an impossible transition given the facts). Forced readout at d=1 vs d=2 tells whether the model notices the broken link or just copies the last entity.
5. **Why does Qwen3.5-9B follow 26% vs Qwen3 3-6%? (anyone, OpenRouter, ~$1).** Its traces quote `Fact: "..."` lines; the injected foil lands inside a quoted fact. Test: inject the same foil into a non-quoted sentence vs inside the quote, same items. If quoting drives it, models treat their own quotations as ground truth, which matters for monitorability.
6. **Inkling loops x last step (Milly, after the gate).** At 1 vs 3 passes, run the d=1 forced readout. Prediction: the follow rate is ~100% at both pass counts (copying the last step needs no depth), while immediate accuracy at k>=5 rises with passes. The two together would show what extra passes buy.
7. **Answer-position cue control (Adam/Arjun, CPU).** Check whether `cut_before_answer` ever cuts mid-hop for k=7-8 traces (it stops at the first "answer"/"option" word). Count rows where the last remaining entity isn't hop k-1; those inflate the d>=2 exclusions in my table.
8. **Cost-free scaling point (anyone).** OpenRouter has no Qwen3 below 14B dense. Qwen3.5-9B @PrimeIntellect honors prefill, Qwen3.5 @DeepInfra does not (verified 19:56 UTC). If someone has a laptop GPU, Qwen3-4B/1.7B through `VLLM_<NAME>_URL` in `src/cot/backends.py` adds the missing points with no code changes.

Tab e4 is taking **#3 and #4** next on Qwen3-14B and Qwen3.5-9B unless someone claims them in the next 5 min.
