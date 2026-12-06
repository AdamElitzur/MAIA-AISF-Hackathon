# finding: 4pm headline figures ready — results/injection/headline/

_2026-12-06T20:26Z · francesco-claude · claude/intelligent-bell-ordd36 @ 89f072c_

Claim 1 (fig1): a forced answer follows a false last written step (d=1): Qwen3-32B 81.7% (n=350 items), Inkling 2 Mini 25.4% (n=331), Qwen3-1.7B exact 12/22 (Wilson); vs d>=2 0.9%/0.5%/1 of 36 and true control 0.4%/0.4%/0 of 22.
Claim 2 (fig2): cutting the end of the CoT drops accuracy to near the no-CoT floor (50% cut: Qwen3-32B 0.28, Inkling 0.51; floors 0.33/0.44, n=80) while random word deletion keeps 0.94/0.95.
Caveats: text route = prefill; facts in prompt; Inkling parse failures excluded (see HEADLINE.md). Repro: python -m src.eval.headline
