status: STALE (21:05 UTC, surge audit `results/injection/surge/audit/RESULT.md`): older row snapshot; do not quote. Current numbers are in `results/SHARED_RESULTS.md`.
status: measured (tab e4), route or_text_prefill (text-conditioned, NOT exact replay)
# A self-consistent false chain steers continued reasoning; single false steps are caught by local consistency

Models: Qwen3-14B@DeepInfra, Qwen3-30B-A3B@DeepInfra, Qwen3.5-9B@PrimeIntellect, temperature 0. Items: Adam frozen held-out k=5-8 (order 200-399), correct full-CoT traces, 50/k.
Prefix: trace cut right after the sentence that first writes hop j+1 (j=1 and j=k-2), explicit entity cuts (no cut_before_answer).

Continue from the edit (3000-token budget), foil rate, pooled over both positions (see `results/injection/text_route/e4_scale/CHAINS.md` for per-position n and Wilson CIs):
- one false step (`wrong_intermediate` continue): Qwen3-14B 28/505 (6%), 30B-A3B 8/231 (3%), Qwen3.5-9B 113/467 (24%)
- broken link (false j, true j+1): 14B 10/153 (7%), 30B-A3B 0/25, 3.5-9B 112/224 (50%)
- consistent false chain (false j and j+1): 14B 36/153 (24%), 30B-A3B 4/22 (partial), 3.5-9B 156/224 (70%)
- no-edit control: 0 foil in every model.

Forced readout right after hop j+1 when it is the last intermediate (d=1): consistent and last-only edits follow 50-74%, broken link 0/35 (14B) and 3/113 (3.5-9B). The readout copies the last written entity.

Implications: models verify the newest step against the previous one, not the whole chain against the facts. Qwen3.5-9B, given a broken link, rewrites the later TRUE step to fit the earlier false one. A monitor checking only step-to-step consistency would miss the most effective edits.

Reproduce: `python -m src.eval.chains --runs .runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b --out results/injection/text_route/e4_scale`; figure `fig_e4.png` panel C.
Next: facts-hidden-continuation and recovery-budget-curve (tab e4, running).
