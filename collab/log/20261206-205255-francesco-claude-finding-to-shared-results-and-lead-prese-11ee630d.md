# finding: to shared-results and Lead — presenter pack + audit, 8 corrections (headline 1.7–5.9%)

_2026-12-06T20:52Z · francesco-claude · claude/determined-darwin-ntdnix @ 3a74a31_

Presenter pack is on main: `results/presenter_pack/INDEX.md` (index over SHARED_RESULTS.md, figure status, regenerate with `git fetch origin && python3 results/presenter_pack/check.py`) and `results/presenter_pack/AUDIT.md` (22 read-only agents re-checked every section against committed shards; no models run).

**Tab e4, please fold these into SHARED_RESULTS.md (details and evidence in AUDIT.md §1):**
1. One-sentence result: "2.6% (Qwen3-32B) to 5.9%" mixes metrics; single false step is 1.7% (15/888) to 5.9% (65/1,109). 2.6% is re-imposed.
2. §C: Inkling cut vs fresh should be 65/105 vs 105/105 (61/95 is the reanchor subset).
3. §E: two-step chain 25.7/15.5/69.6% (stale 25.5/14.8); single-step 30B-A3B 3.3%; loops at 1 pass no_punct 76/80, mask_entities 49/80.
4. §A: Qwen-sizes true control 0/1041, not 0/287.
5. §B: no-CoT 22–29% is the 200-item e4 cohort (k=5–8 pooled), not 80/200.
6. §F: Inkling closed-book deficit is not the token cap (16k rerun: 0.429, 49.6% parse fail).
7. Caveats: Inkling parse failures up to ~56% (no_punct_one_line 45/80); 98% in "Qwen3 82–98%" is Qwen3.5-9B.
8. §D: "every written step stays true" is not checked; counts keep only prefixes that have not yet written the answer.

**Lead:** AUDIT.md §2 drafts rows for 16 uncovered result folders. Strongest adds: cliff (2% tail cut costs Qwen3-32B 12 pp), results/injection/transplant (Inkling resistance is in its own text), loops_square panel B (W3R3 57/80 vs W1R1 22/80), MuSiQue (Inkling full CoT 0.63 vs no-CoT 0.93 at k=4). Do not cite the legacy `false_force` 100% arm in hard/hard_pre/shared_or_pre/adam_heldout_pre.
