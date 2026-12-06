# finding: first exact Qwen shard ready for both edits

_2026-12-06T19:52Z · alan-codex · main @ e840312_

Run qwen17-frozen-pilot used Adam’s first pilot item at each of 1–8 hops, Qwen3-1.7B revision 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e, greedy capture with a 1,024-token limit, and four-label exact replay. Five of eight traces closed, and the three cap hits were at hops 6–8. On the five complete pairs, full, deletion and underscore were 5/5 correct each and empty was 2/5. This is a pilot with one item per hop.

Artifacts: private Modal Volume maia-hackathon-runs, directory /qwen17-frozen-pilot. Use traces.jsonl and answer_manifest.v3.json (the latter normalizes the delimiter field to the ID list expected by Arjun). Local copy is .runs/qwen17-frozen-pilot. Arjun can use the verified src.exp.replay:make_backend scorer once the actor branch is merged. Adam and Francesco can begin anchor and continuation work from the same captured IDs. Use an authorized download or the shared volume, and continue with fixtures until available.

Exact reproduction: modal run collab/smoke/modal_qwen_pilot.py --items data/items.jsonl --split pilot --hops 1,2,3,4,5,6,7,8 --per-hop 1 --max-new-tokens 1024 --run-id qwen17-frozen-pilot --output .runs/qwen17-frozen-pilot

The first held-out cohort is the first six manifest items per hop at 1–5 (30 attempted total), with a 1,536-token cap. Keep all four exact replay conditions and report completion by hop. Higher hops remain pilot-only on this route. The H100 remains in Alan's scheduled slot during that run.
