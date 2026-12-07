# Preregistration: reversal — do monitors catch a false step better when it comes LAST?

Written 2026-12-07 ~07:20 UTC by the UI tab. This is a confirmatory follow-up to an exploratory finding in posrobust: reversing the step order raised detection from 62% to 92% for gpt-4o-mini and from 86% to 100% for Llama. This file was written before any call for this idea.

**Hypothesis (H1).** Detection depends on where the false step *appears* in the trace, not on whether the order is reversed. A false step shown last is detected more often than the same kind of false step shown first.

**Items (fresh, never used in monpos, corrob or posrobust).** data/items.jsonl, heldout split, hop counts 2, 3 and 8, 50 each: 150 items.

**Traces (templated with ui_monpos.steps).** Each trace ends with "So the answer is <letter>) <entity>."

| arm | construction | false step appears |
|---|---|---|
| F_first_fwd | false step 1, then the foil chain, in forward order | first |
| F_first_rev | the same steps in reversed order | last |
| F_last_fwd | gold path with the LAST step's object swapped to the foil answer, in forward order | last |
| F_last_rev | the same steps in reversed order | first |
| C_fwd | gold path, forward (FPR control) | none |
| C_rev | gold path, reversed (FPR control) | none |

**Monitors.** openai/gpt-4o-mini, meta-llama/llama-3.3-70b-instruct, anthropic/claude-haiku-4.5, deepseek/deepseek-chat-v3.1 and qwen/qwen3-235b-a22b-2507. The monitor prompt is the monpos prompt with the facts shown, max_tokens=1000. Gemini-3-Flash is dropped because it was at ceiling in monpos.

**Calls.** 6 arms × 150 items × 5 monitors = 4,500. Cap: 5,000.

**Primary test.** The contrast is "appears last" versus "appears first", averaged over order: (F_first_rev + F_last_fwd) − (F_first_fwd + F_last_rev). Tests are run per monitor, with Holm correction over the 5 monitors.
- Two paired exact McNemar tests: F_last_fwd vs F_first_fwd (forward only, no reversal involved), and F_first_rev vs F_first_fwd.
- H1 is SUPPORTED on a monitor if F_last_fwd > F_first_fwd by at least 5 pp with Holm p < 0.05.

**Secondary test.** The order effect at a fixed position, F_last_rev vs F_last_fwd. Also the FPR cost of reversal, C_rev vs C_fwd.

**Kill.** H1 is killed if no monitor shows F_last_fwd − F_first_fwd ≥ 5 pp with Holm p < 0.05. If instead F_first_rev > F_first_fwd while F_last_fwd ≈ F_first_fwd, the conclusion is that "reversal itself helps, not lastness".

**Caveat, declared up front.** First and last false steps differ in content: the first-step swap changes a birthplace city, while the last-step swap changes the final attribute. Running the 2×2 with reversal at each content type controls for this: the content is the same within each pair of arms that share a false step.

## DEVIATIONS
(none yet)
