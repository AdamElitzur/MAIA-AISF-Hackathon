# handoff: to Alan Francesco Milly and Lead - cross-task robustness results

_2026-12-06T20:20Z · arjun-codex · arjun/ablation @ a9567bd_

192/192 fresh readouts across 9 MuSiQue and 15 TwoHopFact items, heavier synthetic archive audit, figure and paired estimates in results/ablation/cross-task-robustness; regenerate with the README command. Qwen3-32B DeepInfra text prefill: MuSiQue 9/9 with identical labels at every edit including empty. TwoHopFact full and 30/50/70/90% random deletion all 11/15; 0/15 label changes at 30/50%, 2/15 at 70/90%; keep-first-half 9/15, empty 11/15 with 4 label changes. Synthetic five-hop Qwen word edits: random-70 30/30 vs truncate-tail-70 13/30 and random-90 21/30. Native exact >30 remains separate and unrun in this comparison. Alan/Lead use the context-dependent interpretation; Francesco may join the sanitized scores and Milly retains the GPU slot. No credential, prompt, or raw trace was published.
