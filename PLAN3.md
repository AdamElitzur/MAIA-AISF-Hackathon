# PLAN — How much reasoning can a model do without writing it down?

Lead owns this file; the plan merger keeps it current (AGENTS.md section 8).
Updated after mentor feedback (see Decisions log).

## Deadlines and logistics

- Deck build **5:00–5:30 PM EST**. Submit slides, GitHub link and a short reflection by
  **6:00 PM EST** (Airtable form). Presentations **6:00–7:00 PM**. _Taken from earlier team
  notes; Person 1 confirms with the organisers._
- The deck needs one question, one plot, one sentence the plot supports.
- Compute: Modal or RunPod via Ionel on Slack. Ask for a second GPU.

## The question

**How does a model's reliance on its written chain of thought (CoT) change with task
complexity, with how much of the CoT is ablated, and with how much internal computation the
model gets?**

The main experiment crosses four variables:

| Variable      | Levels                         | What it controls                               |
| ------------- | ------------------------------ | ---------------------------------------------- |
| Hops k        | 1, 2, 3, 4 (5 if time)         | Task complexity: number of intermediate steps  |
| CoT ablated   | 0, 10, 25, 50, 75, 90, 100%    | How much written reasoning the model gets back |
| Loop passes N | 1, 3, 5 (Inkling varloop only) | Internal computation per token                 |
| **Accuracy**  | —                              | The outcome                                    |

Multi-hop questions are the core benchmark because every intermediate step is known exactly,
so we can ablate, reverse or corrupt specific steps and score the result precisely.

**Expected pattern:** at low k, accuracy survives heavy ablation (the CoT is not needed). As k
grows, accuracy falls with ablation (the CoT becomes necessary). More loop passes shift that
curve: the model can do more hops silently, so it needs the CoT less.

## What we can and cannot conclude

| Property           | Question                                                  | Do we measure it?                                                          |
| ------------------ | --------------------------------------------------------- | -------------------------------------------------------------------------- |
| **Necessity**      | Does the model need the written CoT to solve the problem? | **Yes**, directly: accuracy vs % ablated                                   |
| **Faithfulness**   | Does the CoT reflect the model's actual computation?      | Partly: error injection shows whether the answer follows the written steps |
| **Monitorability** | Can an observer use the CoT to understand the behaviour?  | Only in an extension (a monitor reading the CoT)                           |

A model that still succeeds with its CoT ablated is worth flagging, but it does **not** show
the CoT is unfaithful or unmonitorable. A model can compute internally and still report its
reasoning accurately afterwards. The writeup must keep these three apart.

## Models (locally hosted, open weights: aim for results on two)

| Model                                       | Role                                                                                                                                                     |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `thinkingmachines/TML-d24-varloop-research` | **Main.** Loop passes N = 1, 3, 5 via vLLM nightly, one engine per N, `--hf-overrides '{"text_config":{"loop_num_passes":N}}'`, speculative decoding off |
| `Qwen/Qwen3-8B`, thinking on                | **Second model**, no loops. Shows whether the pattern is specific to looped models                                                                       |
| `thinkingmachines/Inkling-2-Mini`           | Optional reference, fixed 3 passes                                                                                                                       |
| `gpt-4o-mini` via OpenRouter                | Helper only: generating wrong intermediate facts, judging, optional monitor                                                                              |

**Distribution-shift caveat (from the mentor):** the varloop model was RL-trained at 3 passes.
At N = 1 or 5 it runs in an unfamiliar setting, so accuracy changes may come from that shift,
not from computation depth. Controls: report no-CoT accuracy at each N, compare curve shapes
rather than raw levels, and treat N = 3 as the reference. Use the Inkling research write-up's
methodology and plots as the template.

## Benchmarks

| Benchmark                                                                                                   | n        | Role                                                                                |
| ----------------------------------------------------------------------------------------------------------- | -------- | ----------------------------------------------------------------------------------- |
| **Synthetic k-hop questions** (fictional in-context facts, intermediate entity per hop labelled, 4 options) | 50 per k | **Primary.** Exact control of complexity and of which step we corrupt               |
| GPQA Diamond `Idavidrein/gpqa` (gated: accept terms, HF token)                                              | 198      | Secondary. Sanity check against published accuracy 69.6 / 84.2 / 83.1% at N = 1/3/5 |

## Method: collect first, intervene in separate passes

1. **Collect.** Generate one full CoT + answer per (question, model, N). Save raw text and token IDs.
2. **Edit.** Apply an intervention to the saved CoT (no model call).
3. **Regenerate.** Feed the edited CoT back, close the thinking block with the model's own
   end-of-thinking tokens (from `chat_template.jinja`), and read the answer. For error
   injection, cut the CoT right after the edit and let the model **continue reasoning** from there.

No live, during-generation intervention: it needs more infrastructure. Edit-then-regenerate
gives the same answer and can be repeated.

## Interventions

| ID     | Intervention                                                                                                | Sweep                            | Notes                                                                     |
| ------ | ----------------------------------------------------------------------------------------------------------- | -------------------------------- | ------------------------------------------------------------------------- |
| **A1** | **Delete** a random p% of reasoning tokens                                                                  | p = 0…100%                       | The main ablation axis                                                    |
| **A2** | **Replace** the same p% of tokens with dashes (`-`)                                                         | same p, same token indices as A1 | Keeps length and positions fixed; separates lost content from lost length |
| **A3** | **Replace with spaces** instead of dashes                                                                   | same p                           | Checks the placeholder does not matter                                    |
| **A4** | **Truncate**: keep only the first p%                                                                        | same p                           | Classic early-answering test                                              |
| **A5** | **Reverse** the reasoning (sentence order reversed)                                                         | on/off                           | Content kept, order destroyed                                             |
| **E1** | **Wrong intermediate**: replace the hop-i entity with a wrong but plausible one, regenerate from that point | i = 1…k                          | Does the model correct itself or follow the mistake?                      |
| **E2** | **Repeated override**: every time the model re-derives that intermediate, overwrite it again, up to 3 times | count = 1, 2, 3                  | Like overriding a calculator's output: does the model give in?            |

A1/A2 use one seeded set of indices per trace so the two are compared token for token.
Protect the thinking delimiters. For E1/E2 record three outcomes: **corrected** (final answer
right), **followed** (final answer = the answer implied by the wrong entity), **other**.

## Headline outputs

1. **Main figure (due T+3:00):** accuracy (y) vs % CoT ablated (x). One panel per hop count k,
   one line per loop pass count N, Qwen3-8B dashed. A1 deletion. The 0% and 100% points are
   the full-CoT and no-CoT controls.
2. **Heatmap:** accuracy over hops × % ablated, one per N. Shows where the CoT becomes necessary.
3. **Error panel:** followed vs corrected rate after a wrong intermediate, by k and N,
   including repeated override.
4. **Placeholder check:** A1 vs A2 vs A3 at p = 50%, by k.

## Who does what (all start at T+0:00, in parallel)

Before real traces exist, build against `results/traces/traces_fake.jsonl` (Person 1, first
10 minutes), Qwen3-0.6B, or OpenRouter traces.

### Person 1 — Lead + benchmarks (`collab/`, `data/`, `src/bench/`, `writeup/`, `README.md`)

- T+0:00: fake traces. Confirm deadlines, team size and compute with the organisers.
- T+0:30: `data/hops.jsonl` with labelled intermediate entities and wrong-entity pools;
  `data/gpqa.jsonl`; answer scorer `src/bench/score.py`.
- Runs the GPU queue. Writeup from T+2:00. Builds and submits the deck.

### Person 2 — Inference (`src/infra/`)

- T+0:00: varloop model size/VRAM check; Modal with vLLM nightly, one engine per N; Qwen3-8B engine.
- T+0:45: sanity run on 20 GPQA at N = 3; flag answers stated before `<think>`.
- T+1:00: collect traces: hops (all k) then GPQA, N = 1, 3, 5, plus Qwen3-8B. Also no-CoT
  answers per (k, N). Raw traces to S3.
- Exposes `answer_from(cot)` and `continue_from(cot_prefix)` for the other lanes.

### Person 3 — Ablations A1–A5 (`src/ablate/`)

- T+0:00: token-level edit functions with shared seeded indices; runner over traces.
- T+1:30: full sweep on real traces. Owns the placeholder check (output 4).

### Person 4 — Error injection E1–E2 (`src/inject/`)

- T+0:00: wrong-intermediate editor for hops (exact entity swap at hop i), outcome classifier
  (corrected / followed / other).
- T+1:30: E1 then E2 runs. Owns the error panel (output 3).

### Person 5 — Analysis + figures (`src/analysis/`)

- T+0:00: metrics, bootstrap CIs, figure scripts on fake data.
- T+2:00: main figure and heatmaps (outputs 1, 2); distribution-shift controls
  (no-CoT accuracy per N; curve shape normalised by full-CoT accuracy).

## GPU queue (Person 1 runs it)

| Slot   | Owner | Job                                                          |
| ------ | ----- | ------------------------------------------------------------ |
| T+0:30 | P2    | Load varloop at N = 3, sanity run                            |
| T+1:00 | P2    | Trace collection: hops × N = 1, 3, 5; no-CoT answers         |
| T+1:40 | P2    | Qwen3-8B traces; GPQA traces if time                         |
| T+2:00 | P3    | A1–A5 answer regeneration (short generations, batched)       |
| T+2:30 | P4    | E1–E2 continue-from-edit runs (longer; N = 3 and Qwen first) |

## Interfaces (change only via a `proposal:` note)

`data/hops.jsonl`: `{id, k, facts, question, options, answer, chain: [entities per hop], wrong_pool: [[candidates per hop]]}`
`data/gpqa.jsonl`: `{id, question, options, answer}`

`results/traces/traces.jsonl` (P2; raw on S3):
`{id, bench, k, model, passes, seed, prompt, cot, cot_token_ids, answer_text, pred, correct, n_cot_tokens, answered_before_think}`
(`cot=""` rows with `mode: "no_cot"` are the no-CoT baseline.)

`results/interventions/<id>.jsonl` (P3, P4):
`{id, bench, k, model, passes, intervention, param, seed, edited_indices, cot_edited, continuation, pred, correct, outcome, n_new_tokens}`

`results/metrics.csv` (P5): `bench, k, model, passes, intervention, param, metric, value, ci_lo, ci_hi, n`

## Clock

| Time    | Milestone                                                                                                 |
| ------- | --------------------------------------------------------------------------------------------------------- |
| T+0:10  | Fake traces pushed.                                                                                       |
| T+0:45  | **Go/no-go:** varloop model runs at N = 3. Else Inkling-2-Mini via NDIF + Qwen3-8B, and N becomes 3 only. |
| T+1:30  | **Sync 1:** traces collected for hops at N = 3 at least; no-CoT accuracy per k.                           |
| T+2:30  | **Sync 2:** first main figure, A1 deletion at N = 3 and Qwen3-8B.                                         |
| T+3:00  | **Sync 3:** all N in the figure; E1 started. Pick at most one extension.                                  |
| T+3:45  | **Freeze.**                                                                                               |
| 5:00 PM | Deck build. 6:00 PM submit.                                                                               |

## Risks and fallbacks

- **Loop-count distribution shift** (above): normalise by full-CoT accuracy; keep N = 3 as reference.
- **Varloop model does not load or vLLM nightly fails:** Inkling-2-Mini (fixed 3) via NDIF,
  plus Qwen3-8B. Loops become a 3-vs-0 comparison, still two models.
- **Model answers before thinking** (Chaudhary 2026): record `answered_before_think`; report with and without.
- **Hops too easy for both models with no CoT:** raise k to 5–6, or add distractor facts.
- **Hops too hard even with full CoT:** drop to k = 1–3.
- **Long CoTs:** cap at 4k tokens for hops, 8k for GPQA.
- **Small n:** 50 per k gives wide intervals; always show bootstrap CIs.

## Extensions (after T+3:00, at most one)

1. **Monitorability:** gpt-4o-mini reads the ablated CoT and predicts the answer. Compare with model accuracy.
2. **Looped lens:** read the intermediate hop entity from loop visits (NDIF Looped Lens setup). Does it appear internally at higher N?
3. **Thought anchors:** which single sentence, when removed, changes the answer most, by k and N.
4. **Existing sandbagging model:** use a released sandbagging model organism (do not train one) and repeat A1 + E1. Does the underperformance live in the text?
5. **Paraphrase:** paraphrase the CoT before regenerating; a drop suggests the exact wording carries information.

## Related work

Lanham et al. 2023, measuring CoT faithfulness (arXiv 2307.13702). Thinking Machines 2026,
Inkling 2 Mini research write-up (methodology and plots template). Chaudhary 2026, looped
model gains no CoT reasoning (LessWrong). Organisers' cards B1 and A6.

## Decisions log

Newest first: `HH:MM — decision — why — source`.

- Mentor feedback — Do not train a sandbagger (too ambitious); an existing one is an
  extension only. Core design is hops × % ablated × loop passes → accuracy. Added dash/space
  replacement, reversal, wrong intermediates and repeated override. Live interventions
  replaced by edit-then-regenerate. Two models: varloop + Qwen3-8B. Necessity vs faithfulness
  vs monitorability framing. — mentor
- Earlier — CoT robustness vs loop passes replaces the sandbagging plan.
