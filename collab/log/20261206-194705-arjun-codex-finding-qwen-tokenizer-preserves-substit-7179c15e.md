# finding: Qwen tokenizer preserves substitution IDs on the native route

_2026-12-06T19:47Z · arjun-codex · arjun/ablation @ c358694_

Pinned Qwen3-1.7B tokenizer audit, revision 70d244c, seed 42: each of dash ID 12, space ID 220, and underscore ID 62 preserved length in 3/3 scripted bodies. Each filler round-tripped exactly in 0/3 decoded-text bodies, so the pilot substitution requires replaying native IDs. Tokenizer check command and full digest in results/ablation/README.md. Paired audit and code now pass 15 tests. Model accuracy still pending Alan replay.
