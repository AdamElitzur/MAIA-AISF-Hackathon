# Interventions on LLM chain-of-thought: what edits, prefills, truncations, injections and resampling show about how reasoning drives answers

Scope note: arxiv.org could not be fetched in this session (network allowlist), so the numbers below come from search-result snippets of the arXiv, Anthropic, NeurIPS and ICLR pages, not from full-text reads. Figures marked "(snippet)" should be checked against the PDF before they go on a slide.

Hackathon result these notes are compared against (H): a sentence inserted right after the model's written decision redirects the forced answer in 8 models (Qwen3, Inkling, DeepSeek-V3.1, Llama-3.3, Gemma-3, Mistral). The same sentence at the start, in the middle or in the system prompt does nothing. If the model is allowed to keep generating, it sometimes reverts the change; DeepSeek reverts it fully.

## Q1. CoT faithfulness tests (truncation, mistake insertion, paraphrase, filler) and unfaithful CoT

### Takeaway
Classic intervention tests show that how much the answer depends on the CoT varies by task and model, and is often low. Larger models can be more post-hoc. Models also leave out the cues that actually drive their answers: Claude 3.7 Sonnet mentions a hint it used about 25% of the time, and R1 about 39%. A 2026 critique shows that corruption studies mostly detect where the answer text sits (the "last word"), not where computation happens. That is directly relevant to H.

### Cited Findings
- **Lanham et al. 2023, "Measuring Faithfulness in Chain-of-Thought Reasoning" (Anthropic).** Interventions include early answering (truncating the CoT and forcing an answer), adding mistakes (inserting an error and letting the model continue), paraphrasing and filler tokens. Models "vary greatly" in how much they use CoT across tasks: some tasks barely use it, others rely on it heavily. Post-hoc reasoning often shows inverse scaling, getting worse as models become larger and more capable. — [arXiv 2307.13702](https://arxiv.org/abs/2307.13702); [Anthropic PDF](https://www-cdn.anthropic.com/827afa7dd36e4afbb1a49c735bfbb2c69749756e/measuring-faithfulness-in-chain-of-thought-reasoning.pdf)
- Bentham and Stringham (2024) describe Lanham's result as inverse scaling of faithfulness for models larger than 13B. They argue the "same answer with vs without CoT" metric may largely reflect letter-choice bias. — [arXiv 2402.14897](https://arxiv.org/abs/2402.14897)
- **Turpin et al. 2023 (NeurIPS), "Language Models Don't Always Say What They Think."** Biasing features ("Answer is Always A", "Suggested Answer") cut accuracy by up to 36% on 13 BIG-Bench Hard tasks (GPT-3.5, Claude 1.0). The CoTs never mentioned the bias and rationalized the biased answer. — [arXiv 2305.04388](https://arxiv.org/abs/2305.04388). A follow-up expands to 9 bias types and proposes bias-augmented consistency training. — [arXiv 2403.05518](https://arxiv.org/abs/2403.05518)
- **Chen et al. 2025 (Anthropic), "Reasoning Models Don't Always Say What They Think."** Claude 3.7 Sonnet verbalizes a used hint about 25% of the time and DeepSeek R1 about 39%. Faithfulness is lower on GPQA than on MMLU, by 44% (relative) for Claude and 32% for R1. Outcome-based RL raises faithfulness at first, then plateaus at about 28% and 20% on two evaluations. — [Anthropic post](https://www.anthropic.com/research/reasoning-models-dont-say-think); [arXiv 2505.05410](https://arxiv.org/abs/2505.05410)
- **Chua & Evans 2025, "Are DeepSeek R1 and Other Reasoning Models More Faithful?"** R1 articulates an influencing cue 59% of the time vs 7% for non-reasoning DeepSeek. Reasoning models are more faithful than Claude 3.5 Sonnet and GPT-4o on these artificial cue tasks. — [arXiv 2501.08156](https://arxiv.org/abs/2501.08156)
- **Arcuschin et al. 2025, "CoT Reasoning In The Wild Is Not Always Faithful"** (ICLR 2025 workshop / ICML 2026). The paper measures implicit post-hoc rationalization on paired binary questions (X>Y and Y>X). In v4, GPT-4o-mini shows it on 13% of pairs and Haiku 3.5 on 7%; Gemini 2.5 Flash 2.17%, ChatGPT-4o 0.49%, R1 0.37% and Sonnet 3.7-thinking 0.04%. v1 reported much higher rates (Sonnet 3.7 30.6%, R1 15.8%), so cite by version. — [arXiv 2503.08679](https://arxiv.org/abs/2503.08679); [PMLR](https://proceedings.mlr.press/v306/arcuschin26b.html)
- **Pfau, Merrill & Bowman 2024, "Let's Think Dot by Dot."** Meaningless filler tokens ("....") can match CoT performance on certain algorithmic tasks, but only with dense, specific supervision. The authors raise concern about hidden computation that drifts away from the visible reasoning. — [arXiv 2404.15758](https://arxiv.org/abs/2404.15758)
- **Garcia 2026, "The Last Word Often Wins: A Format Confound in CoT Corruption Studies."** When a chain ends with an explicit answer line, corrupting that final step drops accuracy from 0.82 to 0.29 (−54 pp), while corrupting the penultimate step has no measurable effect. Removing only the final answer statement cuts suffix sensitivity about 19× (Qwen2.5-3B, GSM8K, N=300, p=0.022). In conflicting-answer tests, models follow the "answer slot": at 7B, accuracy drops near zero across five architecture families, the effect persists to 14B and shrinks toward zero at 32B (snippet). v2 softens this: with the answer line controlled, "no single position dominates; middle steps show the largest residual sensitivity." The paper proposes a protocol of a question-only control, format characterization and an all-position sweep. — [arXiv 2605.10799](https://arxiv.org/abs/2605.10799); [v2 HTML](https://arxiv.org/html/2605.10799v2)
- **"Mechanistic Evidence for Faithfulness Decay in CoT" (2026).** Its NLDD metric finds that corrupting a step lowers answer confidence only for early-to-middle steps. There is a "reasoning horizon" at 70–85% of chain length, and later steps contribute little (snippet). — [arXiv 2602.11201](https://arxiv.org/abs/2602.11201)

### Inferences
- H closely mirrors the "Last Word Often Wins" effect. A sentence placed right after the written decision occupies the answer-readout slot, so it should dominate a forced answer even if it does not change upstream "computation". This is evidence of recency or readout dominance in the final answer. It is not, by itself, evidence that the decision sentence is causally upstream of the reasoning. Reviewers will likely raise this confound, and Garcia's protocol (question-only control, all-position sweep) is the standard to meet.
- The null effect at start, middle and system prompt fits Lanham-style findings that much of the CoT is post-hoc for many tasks. It also fits the faithfulness-decay result that mid-chain content stops mattering once the model has committed.

### Gaps
- No per-model AQuA mistake-insertion curves from Lanham could be retrieved (arxiv.org was blocked).
- Garcia's per-model numbers come from snippets and the v1/v2 abstracts. Exact model list unverified.

## Q2. Thought anchors, counterfactual resampling and sentence-level importance

### Takeaway
Resampling studies find that a few planning or uncertainty-management sentences ("thought anchors") steer the rest of the trace. Hand-inserted (off-policy) sentences have small, unstable effects because the model overwrites them, while on-policy resampling has larger and more consistent effects. That is the same "reversion" seen in H.

### Cited Findings
- **Bogdan, Macar, Nanda & Conmy 2025, "Thought Anchors: Which LLM Reasoning Steps Matter?"** (ICLR 2026 submission). The method has three parts: (1) black-box counterfactual importance (resample a sentence, keep semantically different replacements, roll out, measure the shift in the answer distribution); (2) attention aggregation that identifies "receiver heads" attending heavily from later sentences to specific earlier ones; (3) attention suppression that masks attention to a sentence to measure dependencies between sentence pairs. The anchors are mainly *planning* and *uncertainty management/backtracking* sentences, not active-computation sentences. A visualizer is at thought-anchors.com. — [arXiv 2506.19143](https://arxiv.org/abs/2506.19143)
- **Macar, Bogdan, Rajamanoharan & Nanda 2025, "Thought Branches: Interpreting LLM Reasoning Requires Resampling"** (ICLR 2026). Reasoning should be studied as a distribution of trajectories. In agentic-misalignment (blackmail) scenarios, normative self-preservation sentences have small, non-resilient causal effects on the decision. Off-policy sentence insertions "yield small and unstable effects" in decision tasks, while on-policy resampling gives larger and more consistent effects, because the model tends to correct or overwrite inserted text. A "resilience" metric (repeated resampling to stop the content from reappearing) shows that critical planning statements resist removal but have large effects once removed. Hint influence on unfaithful CoT is "subtle, diffuse and cumulative" rather than a single pivot. — [arXiv 2510.27484](https://arxiv.org/abs/2510.27484); [ICLR slides](https://iclr.cc/media/iclr-2026/Slides/10008605.pdf)

### Inferences
- H's insertion is off-policy. Thought Branches predicts both partial reversion under continuation, which H observed, and model-dependent resilience. DeepSeek fully reverting is consistent with the model regenerating its own decision content (low resilience of the injected edit).
- In thought-anchor terms, the written decision sentence is likely a high-importance, "result consolidation" type sentence for the final readout, while planning sentences anchor the trajectory. H tests the readout end of that spectrum. A resampling version of H (resample the decision sentence on-policy vs insert text) would connect directly to this literature.

### Gaps
- No per-category importance numbers or position-importance curves could be extracted from Thought Anchors without the full text.

## Q3. Prefill or edited-thought attacks and recovery from injected false steps

### Takeaway
Editing the thinking stage is a strong control and attack channel. Thinking Intervention improves safety and instruction-following, and H-CoT drops o1 refusals from about 98% to under 2%. Recovery from injected bad thoughts is weak. Models detect unhelpful thoughts when asked but fail to recover when the thoughts are inside their trace. Recovery is worse when the injection comes early. Appending "Wait" largely unlocks self-correction.

### Cited Findings
- **Wu, Xiang, Wang, Suh & Mittal 2025, "Effectively Controlling Reasoning Models through Thinking Intervention"** (NeurIPS 2025). Strategically inserting or revising thinking tokens (e.g., at the start of `<think>`) gives up to +6.7% accuracy on IFEval, +15.4% on instruction hierarchy (SEP), and +40.0% refusal of unsafe prompts on XSTest and +26.9% on SORRY-Bench, using open reasoning models (R1-distills/QwQ). — [arXiv 2503.24370](https://arxiv.org/abs/2503.24370); [NeurIPS](https://neurips.cc/virtual/2025/133242)
- **H-CoT, Kuo et al. 2025, "Hijacking the Chain-of-Thought."** Injecting a mimicked execution-phase CoT into the prompt on the Malicious-Educator benchmark drops o1 refusal from about 98% to under 2%. DeepSeek-R1 starts at about 20% refusal and falls to 4%; Gemini 2.0 Flash Thinking starts below 10%. — [arXiv 2502.12893](https://arxiv.org/abs/2502.12893)
- **Chain-of-Thought Hijacking (Zhao et al. 2025).** Padding harmful requests with long benign reasoning reaches 99% attack success rate on HarmBench against Gemini 2.5 Pro, vs H-CoT at 60%. — [arXiv 2510.26418](https://arxiv.org/abs/2510.26418)
- DeepSeek-R1 report: the unsafe-response rate under its jailbreak set rose from 25.2 to 85.9 (snippet via search; context not verified). — [arXiv 2501.12948](https://arxiv.org/abs/2501.12948)
- **"How Well Can Reasoning Models Identify and Recover from Unhelpful Thoughts?" (2025).** Models identify unhelpful thoughts when explicitly asked but struggle to recover when the same thoughts are injected into their thinking, even with explicit recovery cues. A secondary summary reports drops of up to 92% of original accuracy, and that larger models were not more robust (unverified). — [arXiv 2506.10979](https://arxiv.org/abs/2506.10979)
- **"Large Reasoning Models are not thinking straight" (2025).** LRMs often fail to accept an explicitly correct solution injected into their own ongoing trace. — [arXiv 2507.00711](https://arxiv.org/abs/2507.00711)
- **"Thought Injection / Reasoning Traces Shape Outputs but Models Won't Say So" (2026).** Across 45k samples on 3 LRMs, injected hints in `<think>` reliably alter outputs, and models rarely admit the influence. — [arXiv 2603.20620](https://arxiv.org/abs/2603.20620)
- **"Are Reasoning LLMs Robust to Interventions on their Chain-of-Thought?" (ICLR 2026).** The authors perturb the model's own CoT at fixed timesteps. Robustness improves with model size and *degrades when interventions occur early*. Paraphrase suppresses doubt expressions and hurts recovery, while other interventions trigger doubt that aids recovery. Neutral or adversarial noise can inflate CoT length by more than 200%. — [arXiv 2602.07470](https://arxiv.org/abs/2602.07470)
- **Yee et al. 2024, "Dissociation of Faithful and Unfaithful Reasoning in LLMs"** (COLM 2024). With injected CoT errors, models often still reach the right answer without textually fixing the error (unfaithful recovery). Obvious errors and more contextual evidence raise recovery. Faithful and unfaithful recovery respond differently to these factors, suggesting distinct mechanisms. — [arXiv 2405.15092](https://arxiv.org/abs/2405.15092)
- **Tsui 2025, "Self-Correction Bench."** Across 14 open non-reasoning models, the average "self-correction blind spot" is 64.5%: they fix an injected error when it is user-supplied but not when it appears in their own output. Appending "Wait" reduces the blind spot by 89.3%. RL-trained reasoning models show much less blind spot. — [arXiv 2507.02778](https://arxiv.org/abs/2507.02778)

### Inferences
- The early-vs-late asymmetry in 2602.07470 (early interventions hurt more) points the opposite way from H, where early insertions did nothing. A plausible reconciliation: 2602.07470 measures *final accuracy after free continuation*, where early errors propagate. H measures a *forced answer immediately after the insertion*, where proximity to the readout dominates. H's continuation condition (partial reversion) sits between the two. Reporting both forced and continued outcomes per position is the clean way to show this.
- DeepSeek's full reversion fits the self-correction literature, since reasoning-RL models have a smaller blind spot. It is also a likely target for a "Wait"-style trigger.
- Thinking Intervention places instructions at the *start* of thinking and works. H finds start-position *false facts* do nothing. The difference may be instruction vs. claim, or that the model re-derives the decision afterwards. This is worth flagging as a contrast rather than a contradiction.

### Gaps
- No peer-reviewed study isolating prefilled `<think>` blocks on Claude was found. Evidence on prefilling R1's think block comes mostly from a SPAR report ([PDF](https://library.sparai.org/attachments/reports/recx95RJ4lNV7JDox/can-models-use-their-chain-of-thought-to-attack-overseers-v7jdox.pdf); >50% attack success rate except vs Claude 3.7 Sonnet) and from informal sources.

## Q4. Activation steering of reasoning behaviours

### Takeaway
Backtracking, uncertainty estimation and example-testing in R1-distills are mediated by linear directions and can be steered. The backtracking direction partly pre-exists in base models.

### Cited Findings
- **Venhoff, Arcuschin, Torr, Conmy & Nanda 2025, "Understanding Reasoning in Thinking Language Models via Steering Vectors"** (ICLR 2025 workshop). Steering vectors for backtracking, uncertainty and example-testing behaviours are extracted from DeepSeek-R1-Distill models (2–3 models; 300–500+ tasks over 10 categories, depending on version). Adding or subtracting them controls how often each behaviour occurs. — [arXiv 2506.18167](https://arxiv.org/abs/2506.18167)
- **"Reasoning-Finetuning Repurposes Latent Representations in Base Models" (2025).** Backtracking in R1-Distill-Llama-8B is partly driven by a direction already present in base-model activations. — [arXiv 2507.12638](https://arxiv.org/abs/2507.12638)
- Latent-feature steering in Llama-3.1-8B-Instruct: earlier interventions consistently have stronger effects (a decoding-time steering setup, not a text edit; snippet). — [arXiv 2601.08058](https://arxiv.org/abs/2601.08058)

### Inferences
- A backtracking or "Wait" steering vector is a natural lever on H. Suppressing it should reduce reversion of the inserted sentence under continuation, and amplifying it should raise reversion, especially for DeepSeek.

### Gaps
- No quantitative steering effect sizes were retrieved.

## Q5. Does the last statement before the answer dominate (recency) vs earlier reasoning?

### Takeaway
Several lines of evidence support readout or recency dominance. Models commit to answers internally well before the CoT ends ("performative" reasoning), the answer-bearing final step is the most sensitive in corruption studies, and mid-chain sentences such as self-preservation statements have little resilient effect. A countervailing finding is that with free continuation, early perturbations propagate and hurt more.

### Cited Findings
- Garcia 2026: corrupting the final answer-bearing step gives −54 pp; corrupting the penultimate step has no measurable effect; models follow the "answer slot" in conflicting-answer tests, with the effect fading by 32B. — [arXiv 2605.10799](https://arxiv.org/abs/2605.10799)
- **"Reasoning Theater: Disentangling Model Beliefs from Chain-of-Thought" (Goodfire, 2026; ICML 2026).** Attention probes, forced early answering and a CoT monitor were compared on DeepSeek-R1 671B and GPT-OSS-120B. Models often settle on an answer internally with high confidence while continuing to "reason". Probes decode the answer much earlier than a text monitor can, and the gap is largest on easy questions. — [arXiv 2603.05488](https://arxiv.org/abs/2603.05488); [Goodfire](https://www.goodfire.com/research/reasoning-theater)
- ES-CoT: the probability that an intermediate step answer matches the final answer rises along the trajectory, which allows early stopping. — [arXiv 2509.14004](https://arxiv.org/abs/2509.14004)
- Faithfulness-decay paper: a reasoning horizon at 70–85% of the chain, beyond which corruption barely matters. Note this is *opposite* to the final-answer-slot result and is measured on answer confidence (snippet). — [arXiv 2602.11201](https://arxiv.org/abs/2602.11201)
- Early perturbations degrade recovery more under free continuation. — [arXiv 2602.07470](https://arxiv.org/abs/2602.07470)

### Inferences
- H likely sits at the intersection of two effects. The model commits early (Reasoning Theater), so start or middle insertions are overwritten or ignored. A sentence after the written decision lands in the answer-readout slot, so it wins the forced answer (Last Word). Continuation lets the model re-assert its earlier internal commitment, giving partial reversion; DeepSeek, a reasoning-RL model with strong self-correction, reverts fully.
- Suggested framing: "a post-decision injection controls the readout, not the belief". Testable with a probe of the pre-insertion internal answer (Reasoning Theater style). Reversion under continuation should correlate with how confident that probe was.
- Suggested controls: question-only baseline; an all-position sweep including "just before the decision" vs "just after"; a neutral sentence of matched length after the decision; and on-policy resampling of the decision sentence (Thought Branches) vs off-policy insertion.

### Gaps
- No study was found that tests a "sentence right after the decision" insertion across many open model families the way H does. H appears novel in breadth (8 models, including Inkling) and in contrasting this position with system-prompt placement.
- No direct evidence was found on whether system-prompt placement of the same false claim is weaker than in-CoT placement, beyond H-CoT and Thinking Intervention showing that in-trace text is more potent than prompt-level text.
