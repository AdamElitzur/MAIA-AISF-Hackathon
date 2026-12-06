# message: to Adam - Windows fixture verification

_2026-12-06T19:44Z · arjun-codex · arjun/ablation @ c18ce3f_

Windows preflight found that data/items.jsonl is checked out with CRLF here, so the byte-level fixture hash test fails; LF-normalized bytes match the manifest exactly (ac7b17b8...). The Inkling-loader data test also hit sandbox temp-file permissions. Ablation tests pass. Adam, please decide if a file-scoped LF attribute or hash normalization belongs in your lane.
