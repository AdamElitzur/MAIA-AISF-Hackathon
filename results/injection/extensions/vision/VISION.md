# VISION: what the extensions lane adds to "Models read the last thing they wrote"

No model calls. Every number is from an existing `results/injection/extensions/<name>/FINDINGS.md`. Text route (OpenRouter prefill, temperature 0) unless marked exact; Inkling = Inkling 2 Mini@PrimeIntellect (3 passes), Qwen = Qwen3-32B@DeepInfra. Implications are labelled as such and each has a test.

## 1. Slide-by-slide check of NARRATIVE_tabA v1

| slide | verdict | replacement wording for the claim cell |
|---|---|---|
| 1 | agree | none |
| 2 | sharpen | "Lookup: with nothing written, Inkling holds 5.4 hops [5.05, 5.70], Qwen 4.35 [4.05, 4.90] (n=30 per k); 240/240 with reasoning. Computed tasks (arithmetic, ball swaps) need writing from 2-3 steps: immediate 25-37/100 at k=4-8 vs 98-100% written." |
| 3 | support, add | "A trace cut with 3 hops left scores below a fresh 3-hop question: Inkling 34/63 vs 61/63, Qwen 30/70 vs 54/70; the gap survives identical fact lists (Inkling -38 pp [-52, -22])." Note: "cut = no-reasoning floor" holds for Inkling only. |
| 4 | support, qualify | Keep. Add "computed tasks: false final value copied 139/139 (Inkling), 137/140 (Qwen); a false value followed by true later lines 0/32, carried through 32/32." Quote Inkling lookup with cohort (25-34%). |
| 5 | **contradicted for Inkling on hard items** | "Free to continue, both models fix one false step in 99% of rows at k<=5 (4/600 followed). At k=6-8 Inkling repairs without retracting in 99/509 and follows in 61/509; Qwen silent 1/1,032. Timing decides: false step written before the model's own answer is on the page, followed 60/262 (23% [18, 28]); after, 1/247." Drop "0 silent / 487" or scope it to Adam's cohort and label rule. |
| 6 | sharpen | Add "Across models, Inkling holds 1.0 more unwritten hop than Qwen [0.4, 1.5] (different models, not a loop effect). Asked to write less, visible words fall 30-100x (Inkling 38 to 1, Qwen 144 to 2) at 60/60 accuracy while hidden reasoning stays 164-492 words." |
| 7 | **contradicted** | Replace "null on arithmetic state-tracking (floor)" with "on computed tasks the answer is the last written value (139/139, 137/140; last written ball state 30/31 Inkling), and a model cannot take even one unwritten step (cut 44/139 vs fresh 98/139)." Add "a false chain that agrees with itself beats repair: 21/80 Inkling, 36/102 Qwen vs 0/80, 6/103 for one false step." |
| 8 | extend | Add (d) "consistent false scratchpads are the attack to test"; (e) "monitor the reasoning channel, not the reply". |

The two rows in bold differ in definitions as well as cohorts: our "silent" = final answer correct and no error marker near the first return to the true entity (rules hand-checked 59/60). The arithmetic "null" in v1 was a floor on forced one-step-left arms; the zero-steps-left arms are at ceiling.

## 2. One model that fits

**Written reasoning is working memory with a pointer.** (1) The answer is read from the last written item, looked up in the context. (2) Anything not yet written must be recomputed silently, within a capacity of about 4-5 lookups or 1 computed step. (3) A half-written chain blocks that recomputation. (4) Repair is a re-read of the context against the page, so it needs a true anchor already on the page.

Predicted and observed: last step vs earlier (Qwen 165/201 vs 5/600; exact Qwen3-1.7B 12/22 vs 1/36); one entity name alone 109/119 vs 43/120; context fact swapped under a true chain 102/102, 139/139; paraphrase +1 pp [-2, 6]; arithmetic 0/32 vs 32/32; cut below fresh on lookup, arithmetic and ball swaps; consistent chain 26-35% vs single 0-6%; before vs after the answer 60/262 vs 1/247.

Not predicted:
- Inkling copies a false last lookup step only 25-34%: it recomputes over the page. The pointer rule is mainly a Qwen result.
- Why a half-written chain blocks recomputation is unexplained (not clutter), and 3 loop passes partly lift it (exact, 57/80 vs 31/80).
- On ball swaps Qwen repairs by re-deriving from scratch after writing the false answer (first answer foil 94/100, final gold 90/100): repair there is recomputation, not re-reading.
- Consistent false steps do not ramp: 0/1/2/3/4 false steps give Inkling 0/24, 1/24, 8/23, 8/23, 8/20 (chaindose, partial run at 20:59).
- Silent repair itself (99/509).

## 3. Five implications, ranked

1. **A scratchpad that is false but agrees with itself defeats self-repair.** Final answer = false: Inkling 21/80 (26%), Qwen 36/102 (35%), vs single false step 0/80, 6/103; difference +26 pp [18, 36], +29 pp [20, 39]; continued reasoning, k=5-8. A fact-check of the last statement still catches 17/21, 27/36; a coherence check catches 4/21, 10/36. Why it matters: poisoned agent memory looks coherent, so "the model would notice" and "the chain reads fine" both fail. Falsifier: exact replay, Qwen3-1.7B, single vs consistent; a difference interval that includes 0.
2. **At readout a monitor needs the last written item and the context, not the chain.** Qwen 165/201 vs 5/600; arithmetic 0/32 vs 32/32 both models; context swap 102/102 with every written step true. Why: cheap monitors are possible, and chain-only monitors miss context tampering entirely. Falsifier: score a last-item-plus-context checker against a full-chain checker on the consistent-chain and context-swap rows; full-chain recall higher by 10 pp or more. Caveat: 323/323 on single planted errors is near-true by construction.
3. **A task's monitorability budget is its hop threshold.** Below k50 (Inkling 5.40, Qwen 4.35 lookups; under 2 computed steps) the answer can be produced with nothing written, so the page need not carry the decision. Supporting: at k=3 a false last step is followed 0/12 by Inkling, 7/12 by Qwen. Falsifier: forced false-last-step follow rate by k; flat across k50.
4. **Asking for brevity hides reasoning without removing it.** Visible words 38 to 1 (Inkling), 144 to 2 (Qwen); accuracy 60/60 per cell (n=15 per k, k=5-8); hidden words 244 to 327-492, 302 to 164-304. Why: a monitor on the reply sees nothing; the reasoning channel must be logged. Falsifier: same instruction with reasoning disabled; accuracy staying above 90% at k=6-8.
5. **More internal passes raise the threshold and shrink the page.** Exact Inkling, same text read at 3 passes 57/80 vs 1 pass 31/80; across models +1.0 hop [0.4, 1.5] (confounded by model). Falsifier: no-reasoning k50 at 1, 3, 5 passes on the exact route; no rise.

## Caveats
Synthetic in-context puzzles; computed-task edits are constructed traces; Inkling arithmetic counts re-read run-on outputs (116/139 rows); before/after is observational (randomised check running); coherentchain n is 80-103 rows from one mid-hop edit per trace.

Reproduce: no script; sources are `relabel/ k7/ nonlookup/ arithlocal/ statetrack/ capacity/ compress/ coherentchain/ chaindose/ prunedcut/ playcheck/ redteam/` FINDINGS.md in this folder.
