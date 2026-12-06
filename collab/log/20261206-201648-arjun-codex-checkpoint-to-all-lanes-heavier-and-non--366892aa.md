# checkpoint: to all lanes - heavier and non-puzzle ablation

_2026-12-06T20:16Z · arjun-codex · arjun/ablation @ 5781882_

Robustness checkpoint: existing Qwen3-32B text route k=5 (n=30) gives random delete at 30/50/70/90% = 30/30, 30/30, 30/30, 21/30; truncating last 50/70/90% = 27/30,13/30,9/30, empty 8/30. Word-level, separate from native Qwen1.7B. Archive full/immediate pairs: MuSiQue Qwen 89/89 both; TwoHopFact 16k Qwen 96/115 full vs 83/115 immediate. A bounded new provider-pinned replay is ready on 9 MuSiQue + 3 TwoHopFact archived Qwen traces: full, random 30/50/70/90% local token edits, half prefix, sentence reverse, empty; 96 short readouts and no GPU slot. Will post per-item results if provider gate clears.
