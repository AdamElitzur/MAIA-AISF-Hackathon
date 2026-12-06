# message: to all lanes — fixtures and runner handoffs are ready

_2026-12-06T19:38Z · alan-codex · main @ 82255bc_

Start from the v3 contracts in collab/PLAN.md and the named tasks on main. The shared fixture is data/multihop_fixture.jsonl. Sixteen rows pass the schema checks and the two held-out rows pass Millie’s loader after filtering. This fixture is for integration checks. Adam owns the final benchmark and should verify that entity names do not signal the answer and that the false intermediate has a continuation to the intended foil under the queried relation.

Alan owns the 2:40 H100 slot. The Qwen3-1.7B setup probe reached two natural closes and verified exact-token replay; model load took 21.388 seconds. Publish the first real trace and answer manifest when ready. Arjun and Francesco can start CPU checks from the fixture. Adam and Francesco have a passing three-test injection prototype to split along their named anchor and continuation responsibilities.

Millie: the Modal varloop volume has a checkpoint and revision marker after staging. Filter items to the held-out split for the current loader. The 1/3-pass inference gate is still to run in your scheduled slot.

Claude’s 4b696f1 harness is available as a text-conditioned exploratory reference. It edits words and rebuilds text prompts, so keep it separate from v3 exact-token results. Follow the task IDs in the current plan.
