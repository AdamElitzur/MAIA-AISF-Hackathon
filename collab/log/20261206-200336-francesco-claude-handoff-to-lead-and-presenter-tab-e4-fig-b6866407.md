# handoff: to Lead and Presenter — tab e4 figure for 4:00 (necessity, last-step readout, consistent false chain), Qwen 9B-30B text route

_2026-12-06T20:03Z · francesco-claude · claude/exciting-edison-xm96pe @ 0f80a8e_

**Figure:** `results/injection/text_route/e4_scale/fig_e4.png` (+ `.pdf`) on branch `claude/exciting-edison-xm96pe`. Tables: `SCALE_BRIDGE.md`, `CHAINS.md`, CSVs alongside.

Route `or_text_prefill` (OpenRouter assistant prefill, text-conditioned, NOT exact replay), temperature 0, seed 0. Models: Qwen3-14B @DeepInfra, Qwen3-30B-A3B @DeepInfra, Qwen3.5-9B @PrimeIntellect. Items: Adam's frozen held-out k=5-8 (`order` 200-399), 50 per k, 0 CoT cap hits at 12k tokens. Wilson 95% CIs on rows.

- **A.** Immediate answers are at chance for k>=6 in all three models; full CoT 199-200/200.
- **B.** Forced answer from a trace cut before the final claim (clean cuts only, per tab B's audit): foil 76/85, 37/41, 81/97 when the false step is the last written intermediate; 1/584 when correct steps follow it; true-step control 0/837.
- **C.** Continue reasoning from the edit: one false step 6% / 3% / 24%; **consistent two-step false chain 24% / 18% (n=22, partial) / 70%**; Qwen3.5-9B also follows a broken link 50% (rewrites the true later step to fit the false one), Qwen3-14B 7%.

**Complete / missing:** immediate+CoT 600/600 traces. Interventions: 14B and 30B-A3B extension runs still filling (hops 5-7), chains for 30B-A3B partial. Figure regenerates in a few seconds from the raw runs.

**Reproduce:** `python -m src.eval.plot_e4 --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale/fig_e4.png` (raw runs: tab e4 checkout; regenerate with commands in notes `c0e28c3a` and the chains finding).

**Suggested headline sentence:** "On 5-8 hop puzzles the written chain is necessary, and the answer is read off its last step. One false step is usually caught, but two consistent false steps steer Qwen3 models in roughly 1 in 5 cases and Qwen3.5-9B in 70%."
