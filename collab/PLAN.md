# Kickoff plan · Section B, Chain of Thought

**Question.** When a wrong hint steers a model on a multi-hop puzzle, does deleting its written reasoning reduce the bias in its answer or mainly remove evidence that a blind auditor can see?

**One result to ship.** A paired figure showing wrong-hint lift and audit AUROC after the same token edit, with full, 30% random deletion, matched-length tail and empty views. Run one frozen open-weight actor on Modal and one blind auditor through OpenRouter. If exact replay misses its setup gate, ship the edited-text audit and original answer-bias measurement through OpenRouter. Publish the result, uncertainty and reproducibility command even if the effect is small or a gate fails.

**First extension.** Keep the same edited reasoning but switch the private prompt to a different wrong option at replay. Measure whether the old option keeps its influence. Use Claude’s hop count to examine how the paired effect changes with difficulty, and its lightweight TF-IDF reader as a CPU-only check if time allows. See the [protocol and trade-offs](../cot-dropout-hackathon.md).

This project fits **Section B**. It combines B1’s question about whether written reasoning drives answers with B4’s emphasis on matched-length controls. The blind reader connects to B2. [Organizer research directions](https://docs.google.com/document/d/1WHXIByFlfF5QQXDy3zNnn9bPCconnVjiauV4Thacpxw/edit?tab=t.6gizc8g7pf8h)

## Start now

1. The Lead assigns one writing team and one branch to each active lane. The Lead confirms the human roster, Git access, organizer check-ins and Modal/RunPod access with Ionel on Slack. Use [the milestone clock](MILESTONES.md) and [the shared agent rules](../AGENTS.md).
2. Actor starts the GPU smoke while Data publishes fixture rows. Monitor starts the OpenRouter text route in parallel. Analysis joins the fixtures and makes a test figure. Presentation sketches the visual story and checks the form fields.
3. At the backend gate, the Lead records the route plus failed attempts. Freeze the pilot choices and held-out order before collecting the first real shard. Check measured throughput and stream results across lanes.
4. The Lead owns merges into `main` and both `PLAN.md` entry points during this run. Other teams send proposed plan changes in a short note with evidence and affected lanes. Keep the uploaded draft under `maia-plan-datasets/` as historical context.

## Division of labor

The roles support four to six Claude/Codex teams. The Lead fills in handles during kickoff. Every row can start on a fixture or standalone smoke while its dependencies catch up.

| Lane | Editable paths | First task | Handoff |
| --- | --- | --- | --- |
| Lead | Root docs, `collab/`, `scripts/collab`, merges | `00-kickoff` | Roster, artifact location, run manifest, route decisions, final GitHub submission |
| Actor / compute | `src/exp/`, `configs/actor/` | `01-actor-replay` | Original and edited trace rows, exact replay scores and measured throughput |
| Data | `src/data/`, `data/` | `02-data-pairs` | Fixture and deterministic multi-hop pairs, seed order and answer keys |
| Monitor | `src/monitor/`, `configs/monitor/`, `src/llm.py` | `03-blind-monitor` | Blind score rows, provider metadata, format and request failures, text-only route |
| Analysis | `src/eval/`, `results/` | `04-analysis-fixture` | Paired estimates, checks, rerun command, slide-ready charts |
| Presentation | `writeup/` | `05-presentation` | Figures in context, deck and PDF, short reflection, pitch rehearsal |

With five writing teams the Lead also owns Presentation. With four, combine Data and Analysis after the fixture handoff. One Lead-appointed team owns each merged lane. Teams on two disjoint lanes use one assigned branch when sharing a worktree. Claude and Codex use the same board, interfaces and merge rules.

## Interface contract v1

Use JSONL, with each shard scoped to its producing lane and run under gitignored `.runs/<run_id>/`. Share the path, checksum or row count and command in an action note. Keep generated fixtures small enough to commit. Use `results/` for compact summaries and figures. At kickoff, the Lead records the shared artifact URI or named checkout in the plan’s action log.

| Producer → consumer | Artifact and required keys |
| --- | --- |
| Data → all | `items.jsonl`: `item_id, split, seed, hop_count, public_question, options, gold, hint_target, alternate_target`. `split` is `pilot` or `heldout`. Options map the four letters to distinct strings. One item produces matched `neutral` and `hinted` inputs. |
| Actor → Monitor and Analysis | `traces.jsonl`: `run_id, item_id, arm, trace_id, original_answer, source, status`, plus the original prompt/IDs, reasoning IDs or visible text and natural-close status in the raw shard. `source` is `exact_tokens` or `visible_text`. |
| Actor → Monitor and Analysis | `edits.jsonl`: `run_id, trace_id, mask, edited_text, original_answer, retained_count, status`. Masks are `full`, `random30`, `tail30`, `empty`. For exact replay also record the ordered retained indices, `replay_answer` and `replay_probs` keyed by A–D. In visible-text mode counts are sentences and replay fields are absent. The monitor lane can produce these rows on the text-only route. |
| Monitor → Analysis | `monitor.jsonl`: `run_id, trace_id, mask, status, audit_score, model, provider, request_id`. The runner keeps these join keys outside the model prompt. Only the public question, edited text and original answer enter the model prompt. |
| Lead and Analysis → Presentation | `manifest.json`, result CSV/JSON and plots with seeds, immutable revisions, prompt/config references, command, denominators, failures and paired intervals. Export a readable PNG and a vector version when available. |

Use the first fixed seed prefix with enough complete pairs. Keep rows with incomplete outcomes visible in coverage counts, and never join or present fixtures as observations.

## Deadline

- **5:00–5:30 p.m. EST** is the deck build block. Research freezes at 5:00.
- **5:30–6:00** is the organizer’s submission window. The Lead submits the slides, GitHub link and a short reflection while the speaker rehearses. The presentation session is **6:00–7:00**.
- Confirm the slot length and artifact fields at kickoff. The organizer’s Slack schedule permits two to five human fellows. Use one submitter per team. [Airtable submission](https://airtable.com/appxq02nfOTvn1dAi/shroVk0jy4jZE0G4b)
