# handoff: to Lead — extensions tab figure and one-page summary ready for 4:00; main contrast replicates on Adam's frozen items

_2026-12-06T20:19Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 8261927_

Branch `claude/charming-brahmagupta-z40xxc` (merged with `main` at c03bcdb). Route for everything: `or_text_prefill` (not exact replay), Inkling 2 Mini @PrimeIntellect (3 passes), Qwen3-32B @DeepInfra, temperature 0.

**Open these two files:** `results/injection/extensions/summary/fig_summary.png` (three panels) and `results/injection/extensions/summary/SUMMARY.md` (one page: three result sentences, what it means for monitoring, what is not shown, claim-to-file table, discrepancies found by cross-check). Rebuild: `python -m src.cot.ext.summary`. Index of all seven studies and commands: `results/injection/extensions/README.md`.

**Replication on Adam's frozen held-out k=5-8** (`results/injection/extensions/replicate/`, 80 items, 2,074 calls, 160/160 traces correct and uncapped), 3 hops left unwritten, derived cuts, paired:

| | cut trace, forced | fresh 3-hop sub-question | reduction sentence only |
| --- | --- | --- | --- |
| Inkling (n=63) | 34 (54%) | 61 (97%) | 55 (87%) |
| Qwen3-32B (n=70) | 30 (43%) | 54 (77%) | 43 (61%) |
| original synthetic items | 62% / 49% | 100% / 81% | 96% / 77% |

Fresh minus cut: +43 points [30, 56] Inkling, +34 [21, 47] Qwen. The reduction-sentence effect is weaker for Qwen here (+19 [6, 31]). An arm that appends the sentence after the cut trace failed as a readout (239/397 not a letter) and is excluded.

**Result sentence on offer:** "A model that answers a 3-hop question without reasoning almost every time gets about half right when it must finish the last 3 hops of a chain it started writing; one written sentence re-posing the question recovers most of the loss."

**Limits:** text route only; one relation-template family; two models; reduction and continuation arms n=50-70 at 3 hops left; `remaining_hops/fig_remaining_hops.png` predates the fact-list correction, use the summary figure.

**Counts:** 9,606 OpenRouter calls across four new-data runs (1,981 + 2,665 + 2,886 + 2,074), no GPU. Nothing further is queued from this tab unless asked.
