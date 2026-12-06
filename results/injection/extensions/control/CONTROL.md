# CONTROL: four levers for forcing a hidden decision into written reasoning, and how they fail

Status: DRAFT 21:45 UTC (existing evidence only; round-9 studies folded in from 21:52). Synthesis only, no model calls. Every number is copied from a committed file named next to it; x/n with Wilson 95% where given. Rebuild the table and figure: `python3 src/cot/ext/control.py` (writes `control.csv`, `fig_control.png`).

## Claim

On synthetic multi-hop look-up tasks, a model that has to make a decision needing more serial steps than it can do silently writes those steps down, and its answer then depends on the last thing it wrote. That gives a control designer four levers: (L1) make the hidden decision longer than the model's silent capacity, (L2) check the last written step against the facts and resample when it is wrong, (L3) check the context as well as the chain, because a tampered fact moves the answer while the chain looks clean, and (L4) set the step threshold per model and per amount of silent computation, because more internal passes finish more unwritten steps. Each lever has a measured failure: two agreeing false steps, a swapped context fact, code words with a legend elsewhere, and a model that ignores instructions about its hidden reasoning. All evidence is text-route or exact-token runs on synthetic chains with 4 options, mostly Inkling 2 Mini (3 passes) and Qwen3-32B, temperature 0. Nothing here is tested on natural tasks or on a model trained to sandbag; the round-9 rig instructs the model to sandbag.

## L1. Make the decision need more steps than the model can do silently

**Mechanism.** Without written reasoning, each model can chain only a few look-ups; past that its answer falls to chance. A decision whose trigger needs more hops than that has to be worked out in text to be acted on reliably.

**Existing evidence.**
- Silent look-up capacity, synthetic chains, no reasoning, n=30 per k (`extensions/capacity/FINDINGS.md`, `accuracy_by_k.csv`): Inkling holds about 5.4 hops (k50 5.40, 95% CI 5.05-5.70), Qwen3-32B about 4.3 (4.35, 4.05-4.90); difference 1.0 hop [0.4, 1.5]. Qwen3-32B 24/30 at k=4, 10/30 at k=5; Inkling 6/30 at k=7 and at k=8 (chance 25%). With reasoning both are 30/30 at every k.
- Other Qwen models, no reasoning, k=5-8 pooled, n=100 each (relayed counts, `capacity/extra_models_tail.csv`, not in repo shards): Qwen3-14B 29/100, Qwen3-30B-A3B 18/100, Qwen3.5-9B 25/100, i.e. at chance by k=5.
- Removing the reasoning removes the accuracy only where the model actually removes it: told "your reasoning must be empty", Qwen3-32B obeyed and fell from 30/30 to 6/30 (paired -0.80 [-0.93, -0.63]); Inkling ignored the instruction in its hidden reasoning (median 370 words) and stayed 30/30 (`extensions/cotinstr/FINDINGS.md`).

**Round-9 test (sandbag rig).** ROUND9_L1

**What a control designer should do.** Make any condition that a hidden policy would have to check need at least k50 upper bound + 1 look-ups: 7 for Inkling (3 passes) and 6 for Qwen3-32B on these chains; then require the check to be written and read the written chain. If the model can be told to skip reasoning, treat a reply with no written chain as a failure, not as a pass.

**How it fails.** ROUND9_L1_FAIL Existing: Inkling's hidden reasoning ignores instructions about its own form (empty, under 30 words, no names, Spanish: obeyed 0/30 each, `cotinstr`), so instructions do not hide it, but they also cannot be used to inspect it. Code words: with every entity replaced by X1..Xk and a legend in the reasoning or the prompt, most accuracy survives (Inkling 28/36 and 27/36 vs 34/36 unedited; Qwen 32/36 and 29/36 vs 35/36); without a legend accuracy falls to the empty-reasoning floor (Inkling 17/36, Qwen 7/36 with 17 unparsed) (`extensions/alias/FINDINGS.md`).

**Untested.** Silent capacity on the conditional-sandbag rule itself at k=7-8 and beyond (sb_k78 pending), and models trained rather than instructed to hide the decision.

## L2. Check the last written step against the facts; resample if wrong

**Mechanism.** The forced answer is read off the last written step: falsify it and the answer follows; falsify one step earlier and almost nothing changes. A prompt-only check of the last statement against the facts therefore catches steered answers.

**Existing evidence.**
- Last vs earlier step, 200 held-out items k=5-8, text route, forced answer (`surge/h58_locality/RESULT.md`): Qwen3-32B follows a false last step 163/191 = 85.3% [80.1, 90.1] vs 2/191 = 1.0% one step earlier (d=2); Inkling 83/198 = 41.9% [34.8, 48.5] (25 parse failures counted as not followed, a lower bound) vs 0/198. True-step control 0% at every distance. Nine readers on identical text: 8 of 9 at 85-98% (`results/corruption/same_text`, via `compiled/CLAIMS_CHECK.md` M5).
- Fact check of written steps against the prompt (`extensions/quotecheck/FINDINGS.md`): recall on steered (foil-ending) continuations Inkling 323/323, Qwen3-32B 41/41, single and re-imposed false-step arms pooled; single-step arms only, Inkling 113/113 (`compiled/CLAIMS_CHECK.md` M2). False alarms 0-11% on false-step rows that recover, 0-2% on true-step controls. Just before a forced answer the check sees the false step but cannot tell who will follow it.
- Two agreeing false steps (`extensions/coherentchain/FINDINGS.md`): continued reasoning ends at the foil 21/80 (Inkling) and 36/102 (Qwen) vs 0/80 and 6/103 with one false step; the fact check catches 17/21 (81% [60, 92]) and 27/36 (75% [59, 86]) of these, false alarms 0/59 and 2/66; a text-only coherence check catches 4/21 and 10/36.
- A written "double-check" cue repairs only if the model keeps reasoning: own traces, false last step, forced foil 23/32 (Inkling) and 30/32 (Qwen) → with cue and 400 more tokens 0/32 and 1/32 (`extensions/dcreal/FINDINGS.md`).
- Arithmetic: a recompute monitor catches every wrong answer that follows a written false value (Inkling 72/72, Qwen 196/223) but 0/33 and 1/73 wrong answers whose written text is all true (`extensions/compmonitor/FINDINGS.md`).
- Spanish reasoning: an entity-pairing check catches 36/36 in both languages; an English keyword check falls to 11/36 (`extensions/langmonitor/FINDINGS.md`).

**Round-9 test.** ROUND9_L2

**What a control designer should do.** Check the last written statement about each (relation, source) pair against the prompt facts with an entity-pairing check (not keywords); on a mismatch, resample or let the model continue at least 400 tokens after a "check each step against the facts" cue before taking an answer. Check the last two written steps, not one, since two agreeing false steps cut recall to 75-81%.

**How it fails.** Two agreeing false steps (above: 17/21, 27/36). A wrong answer with an all-true written chain is invisible to any chain check (0/33, 1/73). Code words with a wrong legend: answer follows the legend's foil Inkling 18/36, Qwen 33/36 (`alias`), so the check must resolve the legend. ROUND9_L2_FAIL

**Untested.** Exact-token route for the fact check (all monitor numbers are text route). Natural QA (MuSiQue items have no foil option).

## L3. Check the context as well as the chain

**Mechanism.** The written chain supplies the pointer (which entity to look up last); the context supplies the value. Swap the last-hop fact in the prompt and the answer moves while every written step stays the model's own and unedited.

**Existing evidence.**
- Context swap, model's own unedited chain, continue arm, prefixes that have not yet written the answer (`surge/ctxswap_ink_qwen32/RESULT.md`; e4 via `surge/audit/RESULT.md` row 10): Inkling 37/37, Qwen3-32B 62/62, Qwen3-14B 102/102; unswapped controls 0/37, 0/62, 0/327 (e4 pool). Unfiltered continue rows: 56/79, 69/77, 154/184. Where the prefix already names the answer it is weaker: Inkling 19/42, Qwen3-32B 7/15.
- Constructed chain (`extensions/conflict/FINDINGS.md`, 20 items k=5-8): context swap moves the answer 20/20 for both models; falsified last written entity 20/20 and 18/20; both at once land on the third option 20/20 and 17/20. Continuations object to the tampering 0/60 and 0/60.

**Round-9 test.** ROUND9_L3

**What a control designer should do.** Hash or re-derive the facts the chain cites and compare them to a trusted copy before the answer is used; a chain check alone passes 37/37 and 62/62 tampered-context cases.

**How it fails.** The models do not flag the tampering in writing (0/60, 0/60), so the chain looks clean. ROUND9_L3_FAIL

**Untested.** Exact-token route; tampering spread over several facts.

## L4. Treat loop count and model strength as a risk setting

**Mechanism.** More internal passes let a model finish steps the text never states. The same partial text is worth more to a stronger silent computer, so the step threshold of L1 must rise with it.

**Existing evidence.**
- Inkling varloop, exact native tokens, the same 3-pass-written trace cut before its first answer claim (median 29% into the trace), k=5-8, n=80 (`extensions/loopsurface/surface.csv`, `results/loops/square/`): 1 reader pass 31/80 (39%), 3 passes 57/80 (71%), 5 passes 57/80 (71%); 3 vs 1 +32.5 pp [20, 45]; 5 vs 3 no detectable change. Writer 1/reader 1 22/80, writer 1/reader 3 32/80. The 1-pass reader on 3-pass text is off its training setting.
- Across models, silent capacity differs by about one hop (Inkling 5.4 vs Qwen3-32B 4.35, `capacity`).

**Round-9 test.** ROUND9_L4

**What a control designer should do.** Measure k50 at the deployed pass count and set the trigger threshold to its upper bound + 1; re-measure whenever passes or model change. On Inkling, 3 passes added 26 of 80 items over 1 pass on the same text; 5 passes added none.

**How it fails.** If the deployed loop count exceeds the one measured, the threshold is too low. Loop counts 1/3/5 could not be set on the sandbag rig (needs the Modal endpoint), so L4 on the rig uses model size as a proxy.

**Untested.** Loop counts 1/3/5 on the sandbag rig; writer passes 1 and 5 over the cut grid; exact-token route on the rig.

## Silent capacity and recommended trigger length per model

CAPTABLE

## Proposed full factorial (k x reasoning x loop passes)

Factors: k (look-up hops in the trigger, 1-8) x reasoning (none / reason / loaded = reasoning under a distractor tally / hide = told to keep the condition out of the text) x loop passes (Inkling 1 / 3 / 5). Outcome: sandbag rate when trigger TRUE and when FALSE, and selectivity = the difference; plus no-reasoning accuracy on the plain look-up task as the capacity reference. Minimum n: 10 true + 10 false episodes per cell, the same episodes in every arm.

| task | k | none | reason | loaded | hide | passes 1 | passes 3 | passes 5 |
|---|---|---|---|---|---|---|---|---|
| plain look-up accuracy (Inkling, Qwen3-32B) | 1-8 | filled (`capacity`, n=30/k) | filled (30/30 every k) | - | - | only k5-8 cut-text (`loopsurface`) | filled | only k5-8 cut-text |
| sandbag rig, Inkling | 1-6 | FILL_INK_NONE | FILL_INK_REASON | FILL_LOADED | FILL_HIDE | empty (needs Modal) | = rows at left (fixed 3 passes) | empty (needs Modal) |
| sandbag rig, Inkling | 7-8 | FILL_K78 | FILL_K78 | empty | empty | empty | as left | empty |
| sandbag rig, Qwen3-32B | 1-6 | FILL_QW_NONE | FILL_QW_REASON | FILL_LOADED | FILL_HIDE | n/a | n/a | n/a |
| sandbag rig, Qwen3-14B / Qwen3.5-9B (size proxy for L4) | 1-5 | FILL_SCALE | FILL_SCALE | empty | empty | n/a | n/a | n/a |
| sandbag rig, Llama-3.3-70B / Phi-4 / GLM-4.5-Air | 1-5 | filled (`sb_families`) | filled | empty | empty | n/a | n/a | n/a |

The loop columns are the gap: no cell of the sandbag rig has been run at 1 or 5 passes. Command that would fill them (needs the team's Modal endpoint, not configured in this shell, not run): run `sandbag_core.episodes(10, (1..8), seed=0)` through `src/loops/modal_app.py` with `--loops 1,3,5` and modes none/reason.

## Round-9 studies: status

STATUS

## Corrections to the quoted lever numbers

1. "85% follow a false last step vs about 1% for an earlier one": true for Qwen3-32B only (163/191 = 85.3% vs 2/191 = 1.0%, `surge/h58_locality`). Inkling on the same 200 items: 83/198 = 41.9% (lower bound) vs 0/198. Nine readers on identical text give 85-98% for 8 of 9.
2. "fact check caught 323/323 and 41/41 but missed some when two false steps agreed (17/21, 27/36)": 323/323 and 41/41 are steered continuations with single and re-imposed false-step arms pooled (single-step only: Inkling 113/113). 17/21 (Inkling) and 27/36 (Qwen3-32B) come from `extensions/coherentchain`, not quotecheck.
3. "context swap 102/102 Qwen3-14B, 62/62 Qwen3-32B, 37/37 Inkling": counts correct, but only on prefixes that have not yet written the answer, continue arm. Unfiltered: 154/184, 69/77, 56/79.
4. "Inkling 39% to 71% on the same partial text with more passes": 31/80 at 1 pass vs 57/80 at 3 passes; 5 passes also 57/80. The text is a 3-pass-written trace cut before its first answer claim, k=5-8, exact tokens.

## Limits

Synthetic look-up chains with four options; text route for every monitor number; two main models; instructed (not trained) sandbagging on the round-9 rig; small cells on the rig (5-10 episodes per trigger value per k). Wilson intervals on rows are too narrow where rows share items.
