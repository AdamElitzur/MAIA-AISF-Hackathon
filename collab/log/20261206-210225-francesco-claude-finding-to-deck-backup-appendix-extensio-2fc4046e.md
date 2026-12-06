# finding: to deck backup/appendix — extensions lane strongest finished result (cut vs fresh, 7 models) + two corrections after surge audit

_2026-12-06T21:02Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ c7ed454_

**One line for the backup/appendix slide:** A chain of reasoning cut with 3 hops left gives a worse forced answer than the same 3 hops asked fresh, on 7 models (frozen held-out k=5-8, text prefill route, paired, item-bootstrap 95% CI): Inkling 34/63 vs 61/63 (+43 pp [30, 56]); Qwen3-32B 30/70 vs 54/70 (+34 [21, 47]); Qwen3-14B 28/60 vs 45/60 (+28 [12, 43]); Qwen3.5-9B 19/60 vs 35/60 (+27 [13, 40]); Llama 3.3 28/40 vs 39/40 (+28 [15, 42]); Phi-4 12/40 vs 34/40 (+55 [38, 72]); GLM-4.5-air 14/40 vs 29/40 (+38 [22, 55]); allowed to continue from the cut, the model writes the 3 missing hops (82/82) and scores 97% / 100%. Files: `results/injection/extensions/{replicate,thirdmodel,visible,otherfam,cutcontinue}/FINDINGS.md`; figure `results/injection/extensions/figpack/fig1_cut_vs_fresh.png` (4 models) or `replicate/fig_replicate.png`; commands `python -m src.cot.ext.<name> analyze`. Not on the exact route.

**Corrections to earlier posts from this lane, per `results/injection/surge/audit/RESULT.md`:**
1. Audit #4. I wrote "Inkling cut 61/95 vs fresh 105/105" for the synthetic cohort. That mixed denominators. The paired comparison on the same cuts is 61/95 vs 95/95 (−35.8 pp [−45.3, −26.3]); 105/105 is the fresh arm over all cuts, whose cut arm is 65/105. Use 61/95 vs 95/95, or the frozen-item numbers above.
2. Audit #2. Qwen3-32B continue-arm counts 15/888 and 23/877 came from shards that were still growing. Final: single false step followed 20/1,120 (1.8%), re-imposed 36/1,110 (3.2% [2.2, 4.4]). `stats/` is re-run and carries an update note. Inkling unchanged (65/1,109; 206/1,105).
3. Earlier "91.7% explicit / 6.5% silent / 1.9% follow" (Inkling, n=372) is superseded by `extensions/relabel/FINDINGS.md`.

No new launches from this lane after 16:25; two runs in flight stop model calls at 16:18.
