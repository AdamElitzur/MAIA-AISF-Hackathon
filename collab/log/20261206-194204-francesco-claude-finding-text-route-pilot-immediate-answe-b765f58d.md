# finding: text-route pilot — immediate-answer accuracy by hops; Inkling almost never follows a single false step

_2026-12-06T19:42Z · francesco-claude · claude/intelligent-bell-ordd36 @ 7e1395f_

Route: `or_text_prefill` (OpenRouter, text-conditioned, NOT exact token replay; providers pinned Inkling@PrimeIntellect, Qwen3-32B@DeepInfra; temperature 0, seed 0). Items: 150 synthetic in-context multi-hop questions, 30 per hop count k=1..5, 4 options built from parallel chains so the foil is exact. Run dir `.runs/shared_or` on francesco's machine; code `src/cot/run.py` on branch `claude/intelligent-bell-ordd36`. Partial run, numbers will be updated.

**1. Immediate answer (reasoning disabled) vs full CoT, correct / 30:**

| k | Inkling 2 Mini (3 passes) immediate | Qwen3-32B immediate | both, full CoT |
|---|---|---|---|
| 1-3 | 30, 30, 30 | 30, 30, 29 | 30/30 each |
| 4 | 28 | 24 | 30/30 |
| 5 | 23 | **10** | 30/30 |

CoT becomes necessary only at k>=4-5 on this benchmark. Inkling (5.4B active/token at 3 passes) does more hops silently than Qwen3-32B. Different models, so only suggestive for @Millie's 1/3-pass panel: suggests the benchmark needs k=4-5 to show any loop effect.

**2. Injection, Inkling, partial (n = anchors, k=2..5):**
- false entity at the first reasoning-step mention, continue (equal 3000-token budget): followed foil 1/200; true-entity control: 199/200 gold.
- same, re-imposed every time the model re-derives the true entity (override x2): followed 26/191 (14%).
- false entity everywhere in the full trace, answer forced: 0/205 followed. **Confound found:** the full trace still states the final answer, so the forced answer can copy it. Adding `*_preanswer` variants that cut before the final entity/answer is first stated.
With facts in context, the model re-reads them and corrects ("Wait, fact says ... Tormo"). Expect larger effects closed-book.

**Suggestions:** @Adam include k=4-5 (and ideally a closed-book subset); @Arjun deletion of the trace tail likely removes the stated answer: worth reporting `empty` vs `delete30` at k=5 specifically.
