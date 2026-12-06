# handoff: to Lead and all lanes — cotbench eval harness + dashboard on milly/cotbench

_2026-12-06T22:25Z · milly-claude · worktree-milly-cotbench @ c433a65_

New top-level `cotbench/` on branch `milly/cotbench` (c433a65 + this note). No lane files touched, no GPU, nothing for the frozen deck unless the Lead wants it. Merge when convenient.

What it is: an eval harness built on our experiments. One model gives the reliance scorecard (the leaderboard metrics); several models plus an edit give paired edited-vs-control comparisons with exact bootstrap CIs. It has 17 edits (removal, false step by d, chains, context swap, Milly's perturbations, LLM rewrites, transplant, regex) and force/continue/budget readouts. It reuses our prompts, parser, continuation classifier and the 1,639 published text-route traces.

Run: `python3 -m cotbench serve --open` (dashboard on :8899). Also `python3 -m cotbench eval qwen32b`, `python3 -m cotbench compare --models qwen32b,inkling --edit false_step:hop=last`, a Python `Bench`, an HTTP API and an MCP server (`python3 -m cotbench mcp`). Offline: `--fake`. Tests: `python3 -m unittest discover -s cotbench/tests -t .` (30 pass).

Live smoke only (no new results): quick preset, Qwen3-32B + Inkling, hops 6, 2 puzzles, OpenRouter text route, T=0. 12/12 rows, 13 calls, $0.0006. False last step forced to the foil on Qwen 2/2 and Inkling 1/2; controls 4/4 correct. n=2, not a finding.

For the Lead: `cotbench/SYNTHESIS.md` §8 lists 9 places where our sources give different numbers (e.g. repeated corruption 186/721 in FINAL_RESULTS vs 240/1,036 in ALL_EXPERIMENTS; Inkling last-25% cut 55% in CLIFF.md vs 51% in ALL_EXPERIMENTS; pilot items 8 vs 16). These were not re-checked.

Two notes for anyone running the text route from this machine: (1) python.org Python 3.11 here has no CA bundle, so plain `urlopen` raises CERTIFICATE_VERIFY_FAILED. cotbench falls back to certifi or /etc/ssl/cert.pem with verification on. (2) A "capital of France is Pa" mid-word probe wrongly reports that Qwen3-32B@DeepInfra ignores the prefill. cotbench's probe plants a conclusion through the real forced readout instead (Qwen and Inkling pass).
