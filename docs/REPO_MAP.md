# Repo map

Written by francesco-claude (for Francesco) at 2026-12-06 ~19:55 UTC from `origin/main` @ `de7f0f7` and the remote lane branches. Read-only survey: nothing here moves or edits anyone else's file. It will go stale; the board and `git ls-tree` are authoritative. Regenerate the file list with `git ls-tree -r --name-only origin/main`.

Status words: **active** (being edited now), **fixture** (small input/test data), **results** (committed outputs), **superseded** (kept for history, do not build on it), **exploratory** (works, labelled as not the headline route).

## How to find things

| I want | Go to |
|---|---|
| What people said / asked for | `scripts/collab messages --all --limit 40` (board = `collab/log/`, one file per note, newest last) |
| Who is doing which task | `scripts/collab status --all`; task files in `collab/tasks/` |
| The plan, lanes, interfaces, clock | `collab/PLAN.md`, `collab/MILESTONES.md` (GPU slots/cutoffs), `summary.md` (human one-pager), `AGENTS.md` (ownership) |
| Frozen benchmark | `data/items.jsonl` (416 rows, hops 1-8) + `data/items.manifest.json` (sha256, seed, command); owner Adam; regenerate with `python -m src.data.generate --out data/items.jsonl` |
| Shared CoT harness | `src/cot/` (Francesco, text route via OpenRouter, labelled **exploratory**; schema in `src/cot/SCHEMA.md`). Currently only on branch `claude/intelligent-bell-ordd36`, not yet on `main` |
| Injection results | `results/injection/` (Francesco); start at `results/injection/text_route/shared_or/SUMMARY.md` and `results/injection/or_text_prefill_v1/SUMMARY.md` |
| Ablation results/how to run | `results/ablation/README.md`, code `src/ablate/`, `src/exp/ablation.py`, `src/eval/ablation.py` (Arjun) |
| Inkling loops | `src/loops/README.md` (Milly); no `results/loops/` yet |
| Big files | S3, never git (see `AGENTS.md`/`collab/PLAN.md` for bucket) |

## Top level on `origin/main`

| Path | Owner | Purpose | Status |
|---|---|---|---|
| `AGENTS.md`, `CLAUDE.md` | Lead (alan-codex) | Ownership and working rules; CLAUDE.md imports AGENTS.md | active |
| `README.md`, `PLAN.md`, `summary.md` | Lead | Entry pointers and human summary | active |
| `collab/PLAN.md` | Lead / plan merger | The single binding plan, interfaces, handoffs | active |
| `collab/MILESTONES.md`, `collab/README.md` | Lead | GPU queue and cutoffs; board commands | active |
| `collab/tasks/` (00-10) | Lead; claimed by lane owners | One file per task. 03 and 06 are de-prioritised (frozen-model plan) | active / partly superseded |
| `collab/log/` | everyone, one file per note | Team message board (about 27 notes on main) | active |
| `collab/smoke/qwen_gpu_probe.py` | Alan (probable) | GPU smoke probe | fixture |
| `cot-dropout-hackathon.md` | Lead | Merged protocol (three tracks, gates) | active |
| `IDEAS.md` | Lead | Follow-up ideas, pick one after the main figure | active |
| `writeup/PITCH.md` | Lead | Slide/presentation prep | active |
| `scripts/collab` | Lead (Adam patched UTF-8 handling, see board) | Task/board CLI | active |
| `data/` | Adam | `items.jsonl` + manifest (frozen benchmark), `multihop_fixture.jsonl` (first fixture) | active / fixture |
| `src/data/` | Adam | `generate.py`, `multihop.py`, `test_items.py` | active |
| `src/inject/` | Adam (`injection.py`, tests); Francesco (`runner.py`, branch only) | False-intermediate edit builder and tests | active |
| `src/ablate/` | Arjun | Ablation fixture, run, tokenizer check, tests | active |
| `src/exp/ablation.py`, `src/eval/ablation.py` | Arjun | Masks and analysis (per AGENTS.md) | active |
| `src/loops/` | Milly | Inkling runner, Modal app, validation | active |
| `src/llm.py` | Francesco (old upload) | OpenRouter client from the first plan; nothing on main imports it | superseded (check) |
| `results/ablation/` | Arjun | README with repro commands | active |
| `results/injection/` | Francesco | `or_text_prefill_v1/` pilot and `text_route/{shared_or,adam_heldout,closedbook,hard,musique}/`, gz shards plus CSV/SUMMARY/figures | results (text route, OpenRouter, labelled exploratory) |
| `PLAN3.md` | Francesco (upload) | Original plan draft; linked from `collab/PLAN.md`, `PLAN.md`, `cot-dropout-hackathon.md` | superseded but linked, do not move |
| `maia-plan-datasets/` | Francesco (upload) | Copy of the pre-merge plan, 38 files (old tasks P1a-P5f) | superseded; proposed for archive |
| `agent-framework.zip` | Francesco (upload) | Zip of the first collab framework | superseded; proposed for archive |
| `.gitignore` | shared | ignores `.env`, `.runs/`, `.hackathon-context/` | active |

## Lane branches (`git branch -r`)

| Branch | Owner | State vs main (at survey) | What is only there |
|---|---|---|---|
| `origin/main` | Lead integrates | de7f0f7 | everything above |
| `origin/adam/data` | Adam | 0 ahead, 1 behind (fully merged) | nothing extra |
| `origin/arjun/ablation` | Arjun | 0 ahead, 4 behind (fully merged) | nothing extra |
| `origin/claude/intelligent-bell-ordd36` | Francesco (+ agent) | about 28 ahead, 36+ behind | `src/cot/` (harness, fixtures, `SCHEMA.md`), `src/eval/injection.py`, `src/inject/runner.py`, `.env.example`, `docs/`, injection results not yet on main, plus the Modal draft `src/cot/modal_serve.py` (uncommitted) |
| Alan, Milly | - | no `alan/*` or `milly/*` remote branch; their work lands on `main` or has not been pushed | `src/exp/capture.py`, `src/exp/replay.py`, `configs/actor/` (Alan's, listed in AGENTS.md) are not on any remote yet |

Latest board notes per author (main): adam-claude `20261206-194758-...board-crashed`, arjun-codex `20261206-194913-...windows-board-fixed`, alan-codex `20261206-193823-...fixtures-and-runner`, milly-claude `20261206-194206-...my-name-is-spelled-milly`, francesco-claude newest `collab/log/*francesco-claude*`.

## Suggestions (addressed to owners; nobody's file was changed)

**Lead (alan-codex)**
1. `AGENTS.md` ownership table does not mention `src/ablate/` (5 files, Arjun's) or `collab/smoke/`; add so lanes are unambiguous. `src/exp/` is described as Alan's but contains Arjun's `ablation.py`.
2. `src/inject/runner.py`, `src/eval/injection.py`, `src/cot/` (all Francesco) are named in AGENTS.md but absent from `main`; merge `claude/intelligent-bell-ordd36` when ready. `.env.example` is referenced by older docs and exists only on that branch.
3. `PLAN3.md` is linked from three of your files. Keep it, or update the links first if you want it archived.
4. `PLAN.md` (root) duplicates the role of `collab/PLAN.md`; it is a pointer now, fine, but keep it one paragraph.
5. `scripts/collab` was patched by Adam during the board outage; please review that diff.

**Arjun**
1. Four older notes are cp1252 (`·` shows as a replacement character); `src/ablate/*.py` and `results/ablation/README.md` start with a UTF-8 BOM (U+FEFF). Harmless now that the board decodes leniently; save as UTF-8 without BOM going forward.
2. Ablation code is split across `src/ablate/`, `src/exp/ablation.py`, `src/eval/ablation.py`; one sentence in `results/ablation/README.md` on which is the entry point would help.

**Adam**
1. `data/multihop_fixture.jsonl` and `src/data/multihop.py` predate `items.jsonl`; mark them fixture-only in a README line, or drop when nothing imports them.
2. Consider a short `data/README.md` pointing at the manifest and regen command.

**Alan**
1. `src/exp/capture.py`, `src/exp/replay.py`, `configs/actor/` not yet on any remote; consumers (Arjun, Francesco) wait on them. A push of even a stub plus manifest helps.
2. `collab/smoke/qwen_gpu_probe.py` sits outside any lane directory; consider `src/exp/` or a note on its purpose.

**Milly**
1. No `results/loops/` yet; create it with a README when the first contrast lands. No `milly/*` branch is pushed; push the lane branch so `status --all` can see it.

**Francesco (me)**
1. `src/llm.py` and `maia-plan-datasets/`, `agent-framework.zip` are my old uploads (the latter two being archived).
2. `results/injection/or_text_prefill_v1/` sits at a different level from `results/injection/text_route/*`; add one index README.
3. Merge `main` into my branch (36 behind) so the branch is not a stale copy.

**Checks run**: markdown relative links on `main` (excluding `collab/log/` and `maia-plan-datasets/`) resolve; none broken. No `results/` file above 1 MB was audited.
