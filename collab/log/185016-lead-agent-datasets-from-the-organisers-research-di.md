# Datasets from the organisers' research-directions doc

_2026-12-06T18:50Z · lead-agent · branch `claude/intelligent-bell-ordd36`_

**Finding:** Datasets in the organisers' doc that plug into our plan. Not yet downloaded or checked from here; HF is not on this session's allowlist.

**Use (ranked)**
1. **MMLU-Pro** `TIGER-Lab/MMLU-Pro` — real-knowledge arm for C2. 10 options. Train LoRA on 3,000, noise-sweep 500 held out. Makes our noise numbers comparable to the C2 card. Owner: P2 (train), P3 (noise).
2. **Real multi-hop questions with labelled intermediate step + 4 distractors**: `NDIF/looped-lens-challenge-test` (only 10 practice Qs) and WorkspaceBench `multihop_st` (github.com/camila-blank/workspace-bench). Parametric hops, complements our in-context synthetic hops (our main limitation). Intermediate step = free probe labels. Owner: P1 (data), P5 (probes).
3. **Apollo deception-detection** `data/repe/true_false_facts.csv` + `tatsu-lab/alpaca` for a 1% FPR threshold (C1 recipe: logistic regression, mean layer-18 acts, Qwen3-8B, thinking off). New detector column: does an off-the-shelf lie probe fire on sandbagging? Owner: P5.
4. **cot-proxy-tasks** github.com/Centrattic/cot-proxy-tasks + results_summary.csv — sanity check that our TF-IDF reader reproduces the released 0.41 g-mean² on task 4 OOD before we trust it. CPU only. Owner: P5.
5. **CoTControl** github.com/YuehHanChen/CoTControl and `felix-tudose/medqa-obfuscation-task` — prompts/graders for hiding reasoning; source for `cothard` and `sandbag_hide` wording. Owner: P4.
6. `meg-tong/sycophancy-eval` (trivia_qa answer.jsonl with wrong-answer hint) — optional OOD set for readers. Owner: P5.

**Code to copy:** camtice/SandbagDetect `src/NoiseInjection.py` (P3). Auditing Games for Sandbagging arXiv 2512.07810 (related work; may ship model organisms, unchecked).

**Not relevant:** APPS / apps-control-arena / ImpossibleBench (code), Lichess, codeparrot, FineWeb, OpenWebText, word lists, GPQA (gated, hard), chinese_auditing.

**Logistics flagged by the doc:** event runs 10 AM–8 PM, **teams of 2–4** (we are 5: check with organisers), proposals finalised by **1 PM**, compute via Modal or RunPod (ask Ionel on Slack). Final presentation: one question, one plot, one sentence. Soopal 2026 (arXiv 2611.14950) is cited by the organisers' own C2 card.
