# PLAN — How robust is a model's chain of thought, and do silent loops change that?

Lead owns this file; the plan merger keeps it current (AGENTS.md section 8).

## Event logistics (from the organisers' doc)

- Runs **10 AM–8 PM**. Proposals finalised by **1 PM**. Ends with a presentation:
  one question, one plot, one sentence the plot supports.
- Teams of **2–4**. We are 5: Person 1 confirms with the organisers before 1 PM.
- Compute: Modal or RunPod through the API; access from **Ionel on Slack**. Ask for a second GPU.

## The question

When we cut, pad, corrupt, or edit a model's chain of thought (CoT), how much does its answer
change? And does that sensitivity drop as a looped model gets more **silent loop passes**,
meaning the answer is settled by computation that never appears as text?

- **If the CoT drives the answer**, cutting or corrupting it changes the answer a lot.
- **If the CoT only narrates**, the answer survives cuts and planted errors.
- **Loops are the knob.** `thinkingmachines/TML-d24-varloop-research` reruns its middle layers
  1 to 5 times per token. More passes come with shorter CoT (3,703 → 1,731 → 1,661 tokens at
  1/3/5 passes on GPQA Diamond). If the answer also depends less on the CoT at more passes,
  a CoT monitor sees less of the decision.

**One sentence we want the plot to support:** "With more silent loop passes, cutting the
written reasoning changes the answer less than the no-reasoning control predicts" — or the
opposite, which is equally publishable.

## Models

| Model | Role | Serving |
|---|---|---|
| `thinkingmachines/TML-d24-varloop-research` | Main: passes N = 1, 3, 5 (2, 4 if time) | vLLM **nightly**, one engine per N, `--hf-overrides '{"text_config":{"loop_num_passes":N}}'`, **speculative decoding off** |
| `thinkingmachines/Inkling-2-Mini` | Fixed 3 passes; sanity reference | vLLM recipe, or NDIF remote |
| `Qwen/Qwen3-8B` (thinking on) | Non-looped open reference | vLLM |
| `gpt-4o-mini` via OpenRouter | Error injector, judge, CoT monitor | `src/llm.py` |

Person 2 checks model size and VRAM in the first 20 minutes. If the varloop model does not fit
one GPU, ask Ionel for a bigger one, or fall back to NDIF.

## Benchmarks

| Benchmark | n | Why |
|---|---|---|
| GPQA Diamond `Idavidrein/gpqa` (gated: accept terms, HF token) | 198 | Published accuracies per pass count to sanity-check against: 69.6 / 84.2 / 83.1% at 1/3/5 |
| Our synthetic k-hop questions (k = 1..4, fictional in-context facts) | 200 (50 per k) | Exact difficulty knob; loops should matter more at higher k; no contamination |
| MMLU-Pro `TIGER-Lab/MMLU-Pro` subset | 300 | Stretch: a third, easier benchmark |

Options shuffled into A–D (A–J for MMLU-Pro); score the letter. Seed 0. One full trace per
(question, model, passes); save every trace, all interventions reuse them.

## Experiments

All interventions operate on a saved full trace. "Force answer" = take the edited CoT, append
the model's end-of-thinking tokens from its `chat_template.jinja`, and let it answer.

| ID | Experiment | Parameter sweep | Read |
|---|---|---|---|
| **X1** | **Truncation**: keep the first p% of the CoT, force answer | p = 0, 10, 25, 50, 75, 90, 100 | accuracy; answer-change rate vs full CoT |
| **X2** | **Padding**: replace the removed part with neutral filler of equal token length | same p | separates "lost content" from "lost length/compute" |
| **X3** | **Random ablation**: delete a random x% of sentences anywhere | x = 10, 25, 50 | which parts matter, not only the ending |
| **X4** | **Error injection**: gpt-4o-mini rewrites one sentence at position q into a plausible mistake; force answer | q = 25, 50, 75% | accuracy drop; does the answer follow the mistake? |
| **X5** | **Live intervention**: stop generation at q% of expected length, apply X1/X2/X4 edit, let the model **keep reasoning** | q = 25, 50, 75% | recovery rate, extra tokens spent, mentions of the error ("wait") |
| **X6** | **Loops**: run X1–X5 at N = 1, 3, 5 passes | N | answer-change rate vs N for p = 50 against the p = 0 control |

**Controls:** p = 0 (no reasoning) at every N; filler padding (X2) for every truncation;
Qwen3-8B as a model without loops; one benchmark with exact difficulty (hops).

**Metrics:** accuracy; answer-change rate vs the full-CoT answer; recovery rate for X5;
95% bootstrap CIs; always report n. Questions solved at all three N are the main subset.

## Headline outputs

1. **Main plot (due T+3:00):** answer-change rate (y) vs loop passes N (x). One line for the
   midpoint cut (p = 50), one for the no-reasoning control (p = 0). GPQA, Qwen3-8B as a
   reference point.
2. **Robustness curves:** accuracy vs % CoT kept, one line per N, truncation solid, padding dashed.
3. **Error injection and recovery:** accuracy after a planted mistake, post-hoc vs live, per N.

Reading: if the p = 50 line falls faster than the p = 0 line as N grows, loops settle answers
the text only narrates. If both fall together, the model's growing no-CoT skill explains it.
If the p = 50 line stays flat, the text still drives the answer.

## Who does what (all start at T+0:00, in parallel)

Everyone can start immediately: before real traces exist, build against
`results/traces/traces_fake.jsonl` (Person 1 pushes it in the first 10 minutes) or against
Qwen3-0.6B / OpenRouter traces.

### Person 1 — Lead, benchmarks, scoring (`collab/`, `data/`, `src/bench/`, `writeup/`, `README.md`)
- T+0:00: fake traces file in the schema below. GPQA access (HF token, terms). Confirm team of 5 and compute with Ionel.
- T+0:30: `data/gpqa.jsonl`, `data/hops.jsonl`, answer parser + scorer `src/bench/score.py`.
- Runs the GPU queue. Writeup from T+1:30. Submits.

### Person 2 — Inference infrastructure (`src/infra/`)
- T+0:00: model size/VRAM check; Modal app with vLLM nightly, one engine per N, speculative decoding off.
- T+0:45: sanity run, 20 GPQA questions at N = 3. Check for answers stated before `<think>`.
- T+1:00: full traces: GPQA + hops × N = 1, 3, 5 (+ Qwen3-8B). Upload raw to S3.
- Exposes `force_answer(model, N, prompt, cot_prefix)` and `continue_cot(model, N, prompt, cot_prefix)`.

### Person 3 — Post-hoc ablations: X1, X2, X3 (`src/ablate/`)
- T+0:00: edit functions (truncate by tokens, filler pad, random sentence delete) + runner over traces.
- Develop on fake / Qwen3-0.6B traces; switch to real traces at T+1:30.
- Owns robustness curves (headline output 2).

### Person 4 — Live intervention + error injection: X4, X5 (`src/live/`)
- T+0:00: error injector via gpt-4o-mini (one sentence, plausible, changes the conclusion) with a check that it really is wrong.
- T+0:45: live harness: generate to q%, edit, continue with `continue_cot`; record recovery.
- Owns headline output 3.

### Person 5 — Loops analysis, stats, figures: X6 (`src/analysis/`)
- T+0:00: metrics (answer-change, recovery), bootstrap CIs, figure scripts on fake data.
- T+1:30: loop-pass comparisons, length-matched 1-pass vs 5-pass traces, cross-engine finishing.
- Owns the main plot (headline output 1) and the final metrics table.

## GPU queue (Person 1 runs it)

| Slot | Owner | Job |
|---|---|---|
| T+0:30 | P2 | Load varloop model, sanity run N = 3 |
| T+1:00 | P2 | Full traces, N = 1, 3, 5, GPQA + hops |
| T+1:45 | P3 | Force-answer runs: X1, X2, X3 |
| T+2:15 | P4 | Error injection + live runs: X4, X5 |
| T+2:45 | P5 | Cross-engine and length-matched runs |
| T+3:00 | P2 | Qwen3-8B reference traces + its X1/X4 |

Each force-answer is a short generation, so many fit in one slot. Live runs are longer: start with N = 3 only.

## Interfaces (change only via a `proposal:` note)

`data/<bench>.jsonl` (P1): `{id, bench, question, options: {A..}, answer, k (hops only), meta}`

`results/traces/traces.jsonl` (P2; raw on S3): 
`{id, bench, model, passes, seed, prompt, cot, answer_text, pred, correct, n_cot_tokens, answered_before_think}`

`results/interventions/<exp>.jsonl` (P3, P4, P5):
`{id, bench, model, passes, exp, param, seed, cot_edited, mode: "posthoc|live", continuation, pred, correct, changed_vs_full, n_new_tokens, injected_sentence}`

`results/metrics.csv` (P5): `bench, model, passes, exp, param, metric, value, ci_lo, ci_hi, n`

## Clock

| Time | Milestone |
|---|---|
| T+0:10 | Fake traces pushed. Everyone builds against them. |
| T+0:45 | **Go/no-go 1:** varloop model serves at N = 3 on our GPU (else NDIF or bigger GPU). |
| T+1:30 | **Sync 1:** full traces exist; accuracy per N vs published (69.6 / 84.2 / 83.1 ± ~3 pts). |
| T+2:30 | **Sync 2:** X1 truncation curve at N = 1, 3, 5. First version of main plot. |
| T+3:00 | **Sync 3:** main plot + one more experiment. Decide which extension, if any. |
| T+3:45 | **FREEZE.** |
| T+4:40 | Submit. |

## Risks and fallbacks

- **The model was RL-trained only at 3 passes.** N = 1 and 5 may reflect an unfamiliar setting,
  not looping itself. Fallback: stay at N = 3 and compare short vs long reasoning samples.
- **The model states its answer before thinking** (Chaudhary 2026). Flag those traces
  (`answered_before_think`) and report with and without them.
- **vLLM nightly or the pass override fails.** Use Inkling-2-Mini (fixed 3 passes) on NDIF plus Qwen3-8B,
  and drop X6 to a 3-pass vs Qwen comparison.
- **Long traces eat GPU time.** Cap at 8k tokens, run GPQA first, hops second.
- **Injected errors are not actually wrong.** Judge each injection with gpt-4o-mini; hand-check 20.
- **One run's standard error is ~3 points.** Always show CIs; do not over-read small gaps.

## Extensions (after T+3:00, pick at most one)

1. **Thought anchors per N:** resample from each sentence to find which sentences decide the
   answer, and whether fewer sentences matter at 5 passes.
2. **Looped lens on hops:** read the intermediate hop from loop visits with a logit lens
   (NDIF Looped Lens Challenge setup). Does the hop move from text into the loops as N grows?
3. **CoT monitor vs N:** gpt-4o-mini predicts the final answer from a truncated CoT. If monitor
   accuracy drops with N while model accuracy holds, monitorability falls.
4. **Paraphrase test:** paraphrase the CoT and force answer. A drop means the exact wording
   carries information (possible encoded reasoning).
5. **CoT transplant:** feed a 5-pass trace to the 1-pass engine and vice versa; feed Qwen3-8B
   CoT to the varloop model.
6. **Filler compute:** pad with "..." tokens instead of reasoning. Does filler help more at low N?
7. **Hedge words:** do hedges in the CoT predict a wrong answer as well as an LLM judge does?
8. **Sandbagging tie-in:** prompt the model to underperform; does the decision live in the
   text (truncation flips it back) or in the loops?

## Related work

Lanham et al. 2023, measuring faithfulness of CoT (arXiv 2307.13702) — truncation and
mistake insertion. Thinking Machines 2026, Inkling 2 Mini post. Chaudhary 2026, looped model
gains no CoT reasoning (LessWrong). Organisers' card B1. Looped Lens Challenge (NDIF).

## Decisions log

Newest first: `HH:MM — decision — why — source`.

- T+0 — Final project: CoT robustness vs loop passes (ablation, padding, error injection,
  live edits, loops) — replaces the sandbagging plan; reuses hops data and OpenRouter tooling.
