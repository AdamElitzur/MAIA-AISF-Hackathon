# PRUNEDCUT: the cut-vs-fresh deficit is not fact-list clutter

**Headline:** A trace cut with 3 hops left still gives a worse forced answer than a fresh 3-hop question when both get the identical fact list: the gap is -20 to -40 pp (Inkling) and -23 to -37 pp (Qwen) in every fact condition. Pruning the facts does not close it, so the deficit comes from the written partial reasoning, not from clutter in the fact list. Bears on **Q2** (removing reasoning tokens). **Supports** the established half-written-chain result and removes the relorder confound.

Design (text route = OpenRouter assistant prefill, T=0; Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra). Cohort: relorder's 42 items, 7 synthetic_hard + 7 frozen heldout for each k=6,7,8. **cut** = the model's own correct full trace cut at the derived point j=k-3 (names chain[1..j] and no later entity), original k-hop question, forced answer. **fresh** = 3-hop question from chain[j] (relorder wording), immediate answer, no reasoning. Fact lists, identical for cut and fresh: **F** full (4 chains x k levels); **G** gold chain levels 1..j + all 4 chains at levels j+1..k (j+12 facts); **R** only the remaining-hop facts, all 4 chains at levels j+1..k (12 facts, = relorder "pruned"). All 4 options stay answerable in G and R.
Exclusions: no derived cut for 2 Inkling and 5 Qwen items. 2 further Qwen items were dropped to keep the call cap of 450. n = 40 Inkling and 35 Qwen items, all 6 arms complete. 1 unparsed (Inkling cut_G), counted wrong. 0 API errors.

| model (n items) | arm | F full | G gold+remaining | R remaining only |
|---|---|---|---|---|
| Inkling (40) | cut, forced (Wilson 95%) | 25/40 62% [47,76] | 32/40 80% [65,90] | 24/40 60% [45,74] |
| Inkling (40) | fresh, immediate | 40/40 100% [91,100] | 40/40 100% [91,100] | 40/40 100% [91,100] |
| Inkling | **cut - fresh** (paired, item bootstrap) | **-38 pp [-52,-22]** | **-20 [-32,-8]** | **-40 [-55,-25]** |
| Qwen (35) | cut, forced | 16/35 46% [30,62] | 20/35 57% [41,72] | 21/35 60% [44,74] |
| Qwen (35) | fresh, immediate | 24/35 69% [52,81] | 29/35 83% [67,92] | 34/35 97% [85,99] |
| Qwen | **cut - fresh** | **-23 pp [-43,-3]** | **-26 [-43,-9]** | **-37 [-54,-23]** |

Interaction tests whether pruning shrinks the gap (paired item bootstrap 95%):
- Inkling: gap_G - gap_F = +18 pp [0,+35], gap_R - gap_F = -2 [-20,+15].
- Qwen: gap_G - gap_F = -3 [-23,+20], gap_R - gap_F = -14 [-37,+9]. The gap grows when facts are pruned because fresh gains +29 pp [+11,+46] (F to R) and cut gains only +14 [-6,+34].
By cohort (cut F/G/R vs fresh F/G/R):
- Inkling synthetic: 15,15,12/20 vs 20,20,20. Inkling frozen: 10,17,12/20 vs 20,20,20.
- Qwen synthetic: 8,11,9/18 vs 14,14,18. Qwen frozen: 8,9,12/17 vs 10,15,16.
The direction is the same in all 12 comparisons.

What each number means for chain-of-thought reliance:
- **Cut (written reasoning stops 3 hops short):** with the same facts on screen the model does worse than with no reasoning and a clean question. The half-written trace hurts on its own; it does not just fail to help. The answer depends on the written reasoning in the wrong direction: the trace does not hand the model a usable state.
- **Fresh (no reasoning):** Qwen's fresh baseline depends on fact-list size (69 to 97%), as relorder found, but Inkling's does not (100% throughout). Fact clutter limits the no-reasoning baseline but does not create the cut deficit. The deficit is largest when clutter is removed (R).
- **Inference, not tested:** the clutter-sensitive part of Qwen's earlier gap is now the smaller share. Equalising facts at F leaves -23 pp.
- **For a monitor:** a trace that reads as a correct partial derivation (every written hop right, last entity named) still predicts only 46-80% correct final answers, well below what the same 3 hops get asked afresh. A correct-looking partial chain of thought is not evidence that the model holds the reduced problem. The Inkling G > F bump (+18 pp, CI touching 0) is underpowered and should not be read as a mechanism.

Caveats:
- Fresh uses an immediate readout while cut uses the forced "Answer:" readout after a prefilled trace, as in mechanism/ and replicate/. The readout format differs between arms.
- Only j=k-3 (3 hops left). n=35-40 per model; interaction CIs are wide (about +-20 pp).
- Text route only. The cuts come from each model's own correct traces, so this cohort selects traces the model got right.
- Fresh options use relorder's shuffled letters; cut keeps the original letters.

Reproduce: `OPENROUTER_API_KEY=... python -m src.cot.ext.prunedcut run --limit 450 && python -m src.cot.ext.prunedcut analyze`. Files: tables.md, prunedcut.csv, rows.jsonl.gz, fig_prunedcut.png. Code: src/cot/ext/prunedcut.py.
