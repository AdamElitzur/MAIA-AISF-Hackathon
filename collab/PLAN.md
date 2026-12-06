# PLAN — fill this in during the first 15 minutes (Lead owns this file)

## The project

- **Research question:** _TODO one sentence_
- **Hypothesis / what we expect:** _TODO_
- **Minimum viable result (must exist by T+3:00):** _TODO one figure or table_
- **Stretch:** _TODO_
- **S3 bucket:** `S3_BUCKET=` _TODO_
- **Models / APIs / compute:** _TODO_
- **Submission deadline (wall clock):** _TODO_

## Lanes

| Lane | Dir(s) | Owner | Delivers |
|---|---|---|---|
| lead | `collab/`, `README.md`, merges | _TODO_ | scope, unblocking, merging to main, final submission |
| data | `data/`, `src/data/` | _TODO_ | dataset / prompts / task setup, loaders |
| experiment | `src/exp/` | _TODO_ | main experiment pipeline, core runs |
| eval | `src/eval/`, `results/` | _TODO_ | metrics, baselines, controls, figures |
| writeup | `writeup/` | _TODO_ | report, slides/demo, related work, limitations |

Rename lanes to fit the project. One owner each. Owner's agent works in the same lane.

## Clock (T = start)

| Time | Phase | Exit criterion |
|---|---|---|
| T+0:00–0:15 | Scope | Question + minimum viable result written above. Lanes assigned. |
| T+0:15–0:30 | Skeleton | Each lane has 2–3 tasks filed. Interfaces between lanes agreed (file formats!) and noted. |
| T+0:30–1:30 | Thin slice | End-to-end pipeline runs on a tiny sample: data → experiment → metric → one ugly plot. |
| T+1:30 | **Checkpoint 1** | 5-min sync. Is the thin slice working? If not, cut scope now. |
| T+1:30–3:00 | Scale + controls | Real runs, baselines, sanity checks. Writeup lane drafts intro/method in parallel. |
| T+3:00 | **Checkpoint 2** | Minimum viable result exists. Decide: stretch or harden. |
| T+3:00–3:45 | Harden | Controls, error bars, one robustness check. Final figures. |
| T+3:45 | **FREEZE** | No new experiments. Only fix, measure, write. |
| T+3:45–4:40 | Write | Everyone feeds the writeup. Limitations section is mandatory. |
| T+4:40–5:00 | Submit | Lead submits. Repo runs from README. Buffer for upload failures. |

## Interfaces between lanes

_TODO: e.g. "data lane writes `data/prompts.jsonl` with fields {id, prompt, label};
experiment lane writes `results/experiment/runs.jsonl` with {id, model, output, seed}"._
Agree on these at T+0:15. Changing one later requires telling everyone.

## Decisions log

One line each, newest first: `HH:MM — decision — why`.
