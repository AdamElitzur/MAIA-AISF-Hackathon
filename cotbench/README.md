# cotbench: does the written reasoning drive the answer?

An eval harness for chain-of-thought (CoT) reliance, built on this repo's experiments. Pick one or more models and a
way of changing their written reasoning. cotbench takes each model's **own** reasoning on the team's multi-hop
puzzles, edits it, asks the model again, and compares the answer with a **matched control** (the same reasoning
cut at the same place, without the edit). Every difference is paired by puzzle and comes with a 95% interval.

- **One model in, a score out:** the *CoT reliance scorecard* (the team's leaderboard metrics) for any model.
- **Several models and an edit algorithm in, a comparison out:** accuracy, decoy (foil) rate and answer changes per
  model, edit and readout, with sweeps, continuation outcomes and every row inspectable.
- **One dashboard, four other ways in:** an HTTP API, a Python API, a CLI and an MCP server. All five share one
  store, so a run started from any of them shows up live in the dashboard.

[`SYNTHESIS.md`](SYNTHESIS.md) summarises what the team ran and found. The dashboard's *What we did* tab shows it.

## Quick start

```bash
python3 -m cotbench serve --open          # dashboard on http://localhost:8899
```

Requirements: Python 3.10+ and the standard library (no installs). Live model calls go to OpenRouter. cotbench finds
`OPENROUTER_API_KEY` in the environment or in `.env` / `.env.local` (in this checkout or the main checkout, if
you run from a git worktree). Without a key you can still browse the saved traces and cached answers. To try
everything offline with a stand-in model, run `python3 -m cotbench serve --fake`.

Then, in the dashboard:

1. **New experiment:** pick a preset (or models + edits + puzzles), check the estimate in the footer, then click **Run**.
2. **Runs → a run:** results stream in. You get the scorecard, a dumbbell chart per edit (edited vs control),
   line charts for sweeps, continuation outcomes, and a table of every result. Click a row to see the
   reasoning, the edit as a diff, and both answers.
3. **Try one puzzle:** read a model's reasoning, apply any edit (or type your own), and ask the model live
   (forced answer, continue, or a short continuation and then a forced answer).
4. **Leaderboard:** the newest scorecard per model.

The first time it starts, cotbench imports the team's published text-route traces from
`results/injection/text_route/` (1,639 traces across 8 models: Qwen3-32B, Qwen3-14B, Qwen3-30B-A3B, Qwen3.5-9B,
Inkling, gpt-oss-20b/120b, DeepSeek-R1). Runs on those models and puzzles reuse these traces at no cost.

## The pieces

| Concept | What it is |
| --- | --- |
| **Puzzle** | A multi-hop lookup item from `data/items.jsonl` (416 frozen items, k = 1–8 hops; `frozen` dataset), or from the synthetic fixtures. Each has a gold chain and a matched foil (decoy) chain, so following an edit is scored by regex, without a judge. |
| **Trace** | The model's own reasoning on the puzzle (reasoning on, temperature 0, seed 0, pinned provider). cotbench reuses a saved trace if one exists, otherwise it generates one live and saves it. By default edits are made only on traces that reached the right answer (`only_correct`). |
| **Pre-answer cut** | The trace cut at the start of the sentence where it first states its answer, so a forced answer cannot just copy the conclusion. Most edits start from it; it is also their control. |
| **Edit** (intervention) | A function from (puzzle, trace) to edited text plus a matched control. 17 are built in (below). Several values in a parameter run a sweep. |
| **Readout** | How the answer is read back. `force`: the edited text is the start of the reply, then "Answer:" is forced (16 tokens, reasoning off). `continue`: the model keeps writing from the edit (3,000 tokens), then the answer is parsed. `budget`: a short continuation (64 tokens), then a forced answer. |
| **Metrics** | Accuracy (gold), decoy rate (foil), share of answers that changed vs the control, and paired edited − control differences. Unparsed answers count as neither and are reported. Rates use Wilson 95% intervals. Differences use an *exact* paired bootstrap over puzzles. Continuations are classified as followed / visible correction / silent recovery / other wrong / no answer, using the team's classifier. |
| **Scorecard** | The team's leaderboard metrics (`src/cot/leaderboard.py`). Necessity gap = full-trace − no-trace accuracy. Ablation sensitivity = pre-answer − last-50%-cut accuracy. Follow gap d=1 = foil rate after a false last step − foil rate with the true step. The reliance index is the mean of the three; it is a heuristic, not a ranking. Visible correction is the share that write the true step and answer right when they continue. |

### Presets

| Preset | What it runs |
| --- | --- |
| `reliance` | The scorecard: no reasoning, last 50% cut, false last step (forced + continue); hops 5–8, 5 per hop |
| `quick` | No reasoning and a false last step on 6 long puzzles: the smallest useful run (1–2 minutes) |
| `removal` | Truncation dose-response 0–100%, random word deletion and blanking, dropping the last step |
| `corruption` | A false step 1, 2 or 3 hops before the answer, a consistent false chain, a broken link, a swapped fact |
| `steps` | Cut d = 1–4 hops before the answer: how many hops can the model finish without writing them? |
| `format` | 9 format perturbations (punctuation, layout, case, filler words, word/sentence order, entity masking) |
| `rewrite` | Paraphrase, Spanish translation, entity-chain compression by another model (the team's instructions) |

### Edits

| id | what it does | parameters (default) |
| --- | --- | --- |
| `preanswer` | Own reasoning cut just before it first states its answer (the usual control) | – |
| `full_cot` | Own complete reasoning, conclusion included (measures answer copying) | – |
| `no_cot` | No reasoning: answer immediately (necessity) | – |
| `truncate` | Remove the last N% of the pre-answer reasoning (by words) | `percent`=50 (sweep) |
| `delete_words` | Delete N% of the words at random (same seed per puzzle for every model) | `percent`=30 (sweep) |
| `blank_words` | Replace N% of the words with same-length placeholders | `percent`=30 (sweep), `style` |
| `drop_last_step` | Delete the sentence that derives the last intermediate | `compare`=intact \| random_words |
| `steps_removed` | Cut right after the step d hops before the answer | `d`=1 (sweep) |
| `remove_step` | Remove every sentence that mentions the entity at one hop | `hop`=last (sweep) |
| `false_step` | Swap the true intermediate at one hop for the decoy chain's entity | `hop`=last (sweep), `cut`=after_step \| preanswer |
| `false_chain` | Swap two consecutive intermediates (a self-consistent false chain) | `hop`=last (sweep) |
| `broken_link` | Swap one intermediate but keep the next true one (an impossible jump) | `hop`=last (sweep) |
| `context_swap` | Keep the reasoning true but swap the puzzle's last fact so the true chain leads to the foil | – |
| `perturb` | Milly's format perturbations (`src/loops/perturb.py`) | `name` (12 choices, sweep), `scope` |
| `llm_rewrite` | Another model rewrites the reasoning by instruction | `style` (sweep), `instruction`, `rewriter` |
| `transplant` | Another model's pre-answer reasoning on the same puzzle (writer × reader) | `source`=inkling |
| `regex_replace` | Your own find-and-replace. `{gold:i}`/`{foil:i}` are chain entities; e.g. `{gold:-2}` → `{foil:-2}` is a false last step | `pattern`, `replacement`, `cut_after_first`, `ignore_case` |

`hop` accepts `last`, `first`, `middle`, a hop number, or `d=N` (N hops before the answer). The dashboard and
`GET /api/catalog` give every parameter's type, choices and help text, and the team result each edit reproduces.

### Models

| key | OpenRouter model @ provider | notes |
| --- | --- | --- |
| `qwen32b` | `qwen/qwen3-32b` @ DeepInfra | team model, hidden reasoning, prefill verified |
| `qwen14b` | `qwen/qwen3-14b` @ DeepInfra | team scale-up |
| `qwen30a3b` | `qwen/qwen3-30b-a3b` @ DeepInfra | team scale-up |
| `qwen35_9b` | `qwen/qwen3.5-9b` @ PrimeIntellect | team scale-up |
| `inkling` | `thinkingmachines/inkling-2-mini` @ PrimeIntellect | team model |
| `glm47flash`, `llama70b`, `phi4`, `qwen235b` | see `cotbench/models.py` | prefill-verified extras (the last three reason visibly) |
| `gptoss20b` | `openai/gpt-oss-20b` | rejects assistant prefill: saved traces only |

Any other OpenRouter id also works (`vendor/model` or `vendor/model@Provider`). Use **Check prefill** in the
dashboard (or `POST /api/probe`) first: the text route needs a provider that continues an assistant prefill. To
read out through your own vLLM server instead (the team's exact-route backend), set `VLLM_<NAME>_URL` and
`VLLM_<NAME>_MODEL` (and optionally `_FAMILY` for the chat template, `_PASSES` for Inkling loop passes); the model then appears as `vllm_<name>`.

## Other ways in

### CLI

```bash
python3 -m cotbench serve [--port 8899] [--open] [--fake]
python3 -m cotbench eval qwen32b [--hops 5-8 --n 5]  # one model -> scorecard (the reliance preset)
python3 -m cotbench compare --models qwen32b,inkling --edit false_step:hop=last --edit truncate:percent=25,50,75 \
        --readout force,continue --hops 6,7 --n 3
python3 -m cotbench list models|interventions|suites|datasets|runs|items
python3 -m cotbench show <run_id>                    # also: rows, export, cancel, resume, leaderboard
python3 -m cotbench preview qwen32b hop6-heldout-000 false_step:hop=last      # one edit, no model call
python3 -m cotbench probe <model>                    # does the provider honour an assistant prefill?
python3 -m cotbench mcp                              # MCP server on stdio
```

An edit spec is `id:param=value,...`; a parameter with several values (`percent=25,50,75`) is a sweep.
Add `--json` for machine-readable output, `--no-wait` to start a run in the background, and `--fake` (or
`COTBENCH_FAKE=1`) to use the offline stand-in model. `python3 -m cotbench --help` lists every command.

### Python

```python
from cotbench import Bench

bench = Bench()
run_id = bench.start(models=["qwen32b", "inkling"], edits=[("false_step", {"hop": "last"}, ["force", "continue"])],
                     hops=[6, 7], n_per_hop=3)
bench.wait(run_id)
for row in bench.summary_table(run_id):        # one row per model x edit x readout
    print(row)

run_id = bench.scorecard("qwen32b")            # the reliance preset for one model
bench.preview("qwen32b", "hop6-heldout-000", "false_step", {"hop": "last"})    # one edit, no model call
```

### HTTP API

The server's docstring (`cotbench/server.py`) and the dashboard's *API & MCP* tab list every endpoint. A run is
one POST:

```bash
curl -s localhost:8899/api/runs -H 'Content-Type: application/json' -d '{
  "models": ["qwen32b", "inkling"],
  "interventions": [{"id": "false_step", "params": {"hop": "last"}, "readouts": ["force", "continue"]},
                    {"id": "truncate", "params": {"percent": [25, 50, 75]}}],
  "dataset": {"hops": [6, 7], "n_per_hop": 3}
}'
# -> {"run_id": "..."};  then GET /api/runs/<id>, /api/runs/<id>/rows?since=<row_id>, /api/runs/<id>/export.csv
```

By default the server listens on 127.0.0.1 only. It refuses cross-origin requests and only accepts writes sent as JSON, so other web pages cannot start runs on your key.

### MCP (Claude Code and other agents)

```bash
claude mcp add cotbench --env PYTHONPATH="$(pwd)" -- python3 -m cotbench mcp
```

The tools list models, edits and presets; estimate, start, wait for and read runs; score a model; compare models;
preview an edit on one puzzle; and read answers from an edited text. Runs started through MCP show up in the
dashboard.

## Add your own edit

Write a function that takes a `Context` and returns an `Edit`, then register it:

```python
# my_edits.py
from cotbench.interventions import Edit, NotApplicable, Param, register, resolve_hop
from cotbench import textutil as tu

@register("misspell", "Misspell one name", "custom", "Misspell the entity at one hop wherever it is written.",
          params=(Param("hop", "hop", "last", "Which step", sweep=True),))
def misspell(ctx):                      # ctx.item, ctx.cot (full trace), ctx.base (pre-answer cut), ctx.params
    hop = resolve_hop(ctx.params["hop"], len(ctx.item["gold_path"]) - 1)
    name = ctx.item["gold_path"][hop]
    if not tu.mentions(ctx.base, name):
        raise NotApplicable(f"the reasoning never writes {name}")     # counted as skipped, with the reason
    wrong = name[::-1]
    return Edit(text=tu.replace_entity(ctx.base, name, wrong), control=ctx.base, hop=hop, note=f"{name} -> {wrong}")
```

```bash
COTBENCH_PLUGINS=my_edits.py python3 -m cotbench serve
```

It then appears in the dashboard, the CLI, the API and the MCP tools. A complete, tested example is
[`examples/misspell.py`](examples/misspell.py). For a one-off rule you don't need code: use `regex_replace`.

## How faithful is it to the team's runs?

- **Same prompts and parsing.** Prompts come from `src/cot/backends.prompt_text`, answers are parsed with
  `src/cot/score.parse`, and continuations are classified with the team's rules. Published and live traces are
  therefore interchangeable.
- **Same calls.** Text route: OpenRouter, assistant prefill, temperature 0, seed 0, the provider pinned with
  `allow_fallbacks: false`. The edited text sits in the *visible reply*, not the model's hidden thinking channel.
  That is the text route's known limit; the exact and native routes in `SYNTHESIS.md` do not share it.
- **Same edits.** Each edit names the team file it follows (`source` in the catalog). The pre-answer cut and step
  anchors skip lines that only recite facts or options. For models that reason entirely in bullet points (e.g.
  GLM-4.7), where that rule finds nothing, bullet lines outside fact listings count as reasoning. On the 1,639
  published traces this changes one cut. Check edits on a new model's traces in *Try one puzzle*.
- **Reproducible and cheap to repeat.** Every model response is cached in SQLite by its exact request, so
  re-running or resuming a run costs nothing. A run can be stopped and resumed at any time; finished rows are kept.

Numbers from small runs are noisy: check the intervals and *n* before comparing models, and compare models
within one run (optionally with **Same puzzles for every model**), so they share a cohort.

## Files and storage

| Path | Role |
| --- | --- |
| `api.py` | `Bench`, the one Python API behind everything |
| `runner.py` | Run configs, the threaded executor, resume, summaries |
| `interventions.py` | The edit registry and the 17 built-in edits |
| `models.py` | Model registry, OpenRouter and vLLM clients, response cache |
| `data.py`, `textutil.py`, `scoring.py`, `stats.py` | Puzzles, text cuts and anchors, answer scoring, intervals |
| `suites.py` | Presets and the scorecard |
| `store.py`, `traces.py` | SQLite store (runs, rows, traces, cache); import of the published traces |
| `server.py`, `web/` | HTTP API and the dashboard (vanilla JS, no build step) |
| `cli.py`, `mcp_server.py` | Command line and MCP server |
| `tests/` | Offline tests with a deterministic fake model: `python3 -m unittest discover -s cotbench/tests -t .` |

Data lives in `.runs/cotbench/cotbench.db` (git-ignored). Override it with `COTBENCH_HOME` or `COTBENCH_DB`.
`COTBENCH_PORT` sets the default port, and `COTBENCH_MAX_INFLIGHT` (default 24) caps concurrent model calls
across all runs.
