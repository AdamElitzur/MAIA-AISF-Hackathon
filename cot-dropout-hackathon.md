# How much reasoning must a model write down?

**Research question.** Across the same verifiable multi-hop tasks, does written reasoning continue to help when we remove it, corrupt a specific intermediate, or let a looped transformer compute more before writing each token?

We retain PLAN3’s unified hops × ablation × internal passes question and the mentor’s two-pass inference design. Collect traces once, edit saved reasoning and restart inference from the edited prompt. Keep the initial sweep small enough for one GPU and use the three tracks to make progress in parallel. [PLAN3 source draft](PLAN3.md)

## Shared benchmark and controls

- Generate fictional 1–4-hop lookup problems with four options, known gold paths and parallel decoy paths. The false intermediate should lead to a prespecified foil. Freeze a pilot/held-out split and order before scoring. Balance hop bands and option positions. Use 4–8 pilot items for each model and an initial 24–40 held-out items across short and long bands. Expand only when throughput is measured.
- Capture a trace and original answer under a pinned model, revision, chat template and generation cap. Save exact prompt/trace IDs for native replay. Record where the thinking block opens and closes, any answer exposure outside it, and incomplete or malformed generations.
- Start with frozen Qwen3-1.7B on Modal and Qwen3-0.6B on the laptop. Capture full and empty references early. Consider a larger Qwen if the small model has a full-trace accuracy floor. The loop track uses the dedicated variable-loop checkpoint.
- Report paired accuracy and foil rates with problem-level bootstrap intervals. Record attempted and complete rows, outcomes by hop band, actual kept token counts and failures. Base percentages on clearly identified cohorts when cap hits or anchors exclude rows.

## Project 1 · Ablate written CoT

**Owners: Alan (capture and exact replay), Arjun (masks and paired accuracy).** For each trace, use a full identity replay, 30% random deletion, the same 30% of positions replaced one-for-one with an ordinary underscore or dash token, and empty. Preserve prompt IDs, role markers, reasoning delimiters and answer slot. Seed the mask by trace ID and validate exact input token counts. Begin with the fixed four-label readout. Match fresh full replay against an independent original readout, and use the no-written-reasoning baseline on the same items.

Plot accuracy versus fraction removed, split by hop band. Use identical sampled indices for the deletion and substitution contrast. Interpret placeholders as a different input as well as a length control. If the first plot exists, add one heavier deletion rate or one fixed early cutoff. Keep reversal and space placeholders for later unless they resolve a specific ambiguity.

## Project 2 · Inject one false intermediate

**Owners: Adam (verified anchors), Francesco (matched continuations and outcomes).** Select one known intermediate that occurs before a stated final answer in the original trace. Branch at the anchored occurrence. Keep the original prefix constant, then supply either the true intermediate or the matched false intermediate that points to the foil. Let the model regenerate the rest with the same token budget and decoding settings. Report whether it selects gold, the implied foil or another answer. Only describe a correction in the written reasoning when the continuation visibly retracts or fixes the false step.

Choose anchor rules on the pilot, verify span boundaries and length, and report cases with ambiguous or missing anchors. Use a same-length irrelevant edit or a true paraphrase as a secondary control if it fits. If natural anchors are rare, use a short scripted prefix with the true or false intermediate and report that diagnostic separately. A correct answer after injection is compatible with recomputation or with disregarding the supplied step. Upstream reasoning could still have mattered. [Lanham et al., truncation and error injection](https://arxiv.org/abs/2307.13702)

## Project 3 · Vary internal loops

**Owner: Millie.** Use `thinkingmachines/TML-d24-varloop-research`, which exposes pass count at inference. The standard Inkling 2 Mini checkpoint has a fixed pass count. The variable checkpoint is about 20 GB. Stage pinned weights and the supported vLLM image on CPU first. Allocate one H100 after the Qwen handoff. [Thinking Machines methodology](https://thinkingmachines.ai/news/inkling-2-mini/) · [Variable-loop checkpoint](https://huggingface.co/thinkingmachines/TML-d24-varloop-research) · [Official vLLM runner](https://vllm.ai/blog/2026-11-20-inkling2mini)

Run 1 and 3 passes on the same items using `text_config.loop_num_passes`, no speculative decoding and fixed cache settings. Confirm each effective pass count and verify the immediate-answer control from emitted text/tokens. Inspect any answer that appears outside the expected thinking region. Collect the full reasoning condition at each pass count with the same generation budget. Test 30% exact replay only after token-prefix and original-answer checks pass for this model. An empty reply from a text-prefill runner and a true immediate-answer condition are separate rows unless their prefixes are verified identical. If a runtime supports only conditioning on decoded text, label it as visible-text conditioning.

**Combined figure.** Use hop bands as panels, accuracy as the y-axis, and full, 30% and empty as x values. Plot 1 and 3 passes separately plus the Qwen comparison where available. If exact Inkling replay misses its gate, present the Inkling full/no-written-CoT contrast and the Qwen ablation curve as separate panels. The research checkpoint received RL at 3 passes. Off-reference settings can shift the model’s behavior, so show the full and empty baselines at each setting and avoid attributing every difference to pure computation depth. [Thinking Machines training and evaluation notes](https://thinkingmachines.ai/news/inkling-2-mini/)

## Scope of the claim

- **Necessity** is how accuracy changes under the specified removal and readout. Stable accuracy can also reflect redundant evidence or fresh computation.
- **Faithfulness** asks whether the written trace describes the computation that happened. Error injection measures behavioral sensitivity to supplied text and can reveal repair; it leaves the original internal computation unobserved.
- **Monitorability** asks what an observer can recover from the trace. It needs a separate audit measurement. Keep the earlier flag-triggered audit and any independent intermediate-reader experiment labeled accordingly.

The original contribution is the paired cross of known hop depth, a matched trace intervention and variable internal passes, with anchored error injection as a complementary readout. The minimum result is a reproducible Qwen ablation plot with a known-depth cohort. Keep the larger sweep, 5-pass comparison, repeated overrides, within-pass activation edits and a released sandbagging model in [IDEAS.md](IDEAS.md).
