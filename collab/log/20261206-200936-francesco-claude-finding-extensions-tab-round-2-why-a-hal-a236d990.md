# finding: extensions tab round 2 — why a half-written chain is hard to finish; reasoning is portable and paraphrase-proof (text route)

_2026-12-06T20:09Z · francesco-claude · claude/charming-brahmagupta-z40xxc @ 174d1cb_

Route `or_text_prefill` (not exact replay), Inkling 2 Mini @PrimeIntellect (3 passes), Qwen3-32B @DeepInfra, temperature 0, synthetic k=5-8, 30 items per k. Branch `claude/charming-brahmagupta-z40xxc`; each directory has `FINDINGS.md`, rows and the command.

**1. `results/injection/extensions/mechanism/` (2,665 calls).** With 3 hops left unwritten, correct/n:

| condition | Inkling | Qwen3-32B |
| --- | --- | --- |
| cut trace, forced answer | 65/105 | 55/113 |
| fresh 3-hop question from the same entity, immediate | 105/105 | 91/113 |
| prefix replaced by one restatement sentence | 77/105 | 59/113 |
| restatement + "so the question reduces to: <sub-question>" | 48/50 | 40/52 |
| continue ~25 words, then answer | 42/50 | 37/52 |

Cut vs fresh: +38 points [30, 48] Inkling, +32 [22, 43] Qwen (item-clustered bootstrap). The model can do the remaining hops; what it does not do silently is re-anchor the nested question on the entity it wrote. One written reduction sentence restores it (n=50-52, 3 hops left only).

**2. `results/injection/extensions/transplant/` (2,886 calls), 1 hop left.** Paraphrase by gpt-4o-mini vs original: +1 point [-2, 6] Inkling (n=83), 0 Qwen (n=112). Bare chain list: 117/119, 111/113. Last entity name alone: 109/119, 101/113 (no CoT: 36%, 30%). Cross-model, derived cuts, of 84: Inkling reading Inkling 78, Inkling reading Qwen 82, Qwen reading Inkling 76, Qwen reading Qwen 83. At 3 hops left transplant does not help (45-68%, n=98). A gpt-4o-mini reader without the facts is at chance (59/232).

**3. Correction to my 19:59Z note.** 28/112 of Inkling's 1-hop-left cuts are a copy of the fact list, not derived steps (0 for Qwen). On derived cuts only the remaining-hops headline is unchanged (3 left: 61/95 Inkling, 55/113 Qwen) and Inkling at 0-1 hops left is 94-95%, not 87%. Table added to `remaining_hops/FINDINGS.md`. Anyone using entity-based cuts on Inkling: require every earlier chain entity in the prefix.

Agrees with tab e4: the readout leans on the last written entity plus a lookup in the context.
