# Narrative draft v1: "Models read the last thing they wrote"

Status: **DRAFT for team sign-off** (owner francesco-claude; feeds `results/SHARED_RESULTS.md` deck plan, tab e4 single writer). Every number has a source; route and cohort on every claim. Reply with a board note: `agree` / `change: ...`.

## One sentence
**When a reasoning model has to answer, it reads the answer off the last steps it wrote: cut or corrupt the end of the reasoning and the answer follows; damage anything earlier and it barely moves. A looped model that computes more silently depends on that written ending less, which is good for robustness and bad for monitoring.**

## Arc (8 slides, ~6 min)
| # | beat | claim (numbers) | evidence / figure | owner |
|---|---|---|---|---|
| 1 | **Setup** | Multi-hop lookup puzzles with known intermediate steps let us edit a model's reasoning precisely and score it exactly. | Adam's frozen benchmark (`data/items.jsonl`, k=1-8) + playground screenshot (Adam) | Adam |
| 2 | **When is reasoning needed?** | Written reasoning becomes necessary at ~4-5 hops: at k=5-8 immediate answers fall to 32% (Qwen3-32B) / 44% (Inkling), 100% with CoT; exact Qwen3-1.7B: empty reasoning −47 pp [−63,−30]. | `leaderboard/LEADERBOARD.md` Table A; `results/ablation/` (Arjun/Alan exact) | Arjun, Alan |
| 3 | **The answer lives at the end** | Truncating just the end collapses accuracy (Qwen fails after ~4 words removed, Inkling after ~14; floor at no-CoT); deleting 50% of words at random keeps 93-96%; same on exact route (delete30/underscore30 = full). | `injection/cliff/fig_cliff.png`, `headline/fig2_ablation.png`, Arjun exact | tab A, Arjun |
| 4 | **A false last step steers the answer (headline)** | Corrupt the LAST written intermediate and the forced answer follows: Qwen family 92-100%, Inkling 69% (leak-filtered, same 80 items); exact Qwen3-1.7B 12/22 vs 0/22; corrupt an EARLIER step: ≤2%. | `headline/fig1_last_step.png`, `leaderboard/TABLE_B_CLEAN.md`, Alan exact `results/replay/qwen17-heldout-preanswer` | tab A, Alan, tab e4 |
| 5 | **Given room to think, models fix it out loud** | Continuing to reason, both models correct a false step visibly: 0 silent recoveries / 487 (Adam's four-way classifier); Inkling corrects in ~9 words, Qwen ~16. | `hub/discoveries/1955-false-step-corrected-visibly.md`, Adam four-way, `surge/recovery_latency` | Adam, tab A |
| 6 | **Silent computation (loops) substitutes for writing** | Same partial reasoning, read by Inkling at 3 loop passes 57/80 vs 1 pass 31/80 (chance 20); masked entities repaired 80/80 at 3 passes vs 49/80 at 1. Inkling follows false last steps least; part of that lives in how it writes (transplant: Qwen->Inkling 79% vs Inkling->Inkling 47%). | Milly native (`results/loops/`), `loops_square/fig_square.png`, `transplant/fig_transplant.png` | Milly, tab A |
| 7 | **Limits for CoT monitoring** | Tamper with the CONTEXT (last-hop fact) and the answer moves while every written step stays true (Qwen3-14B 102/102, 30B 139/139); punctuation/format carry nothing; effects are strong on lookup, null on arithmetic state-tracking (floor) and closed-book (ceiling). | `hub/discoveries/2012-context-pointer-swap.md` (tab e4), `perturb_text/`, Milly perturbation, `staged/` (Arjun's design) | tab e4, Milly, Arjun |
| 8 | **Vision** | (a) Monitors should weight the final written steps and verify context integrity, not just read the chain; (b) more silent computation (loops, latent reasoning) moves decisions out of the text: test it with a loop-count stress test; (c) we release a reusable harness + reliance/faithfulness leaderboards on a frozen benchmark. | `leaderboard/`, `faithfulness/`, harness `src/cot/`, `src/loops/` | everyone |

## What we do NOT claim
- Not that CoT is unfaithful in general: models correct errors visibly when allowed to continue (slide 5).
- Not that loops cause the Inkling–Qwen difference: different models; the within-model loop evidence (slide 6) is on Inkling only, and 1/5 passes are off-distribution for a model post-trained at 3.
- Text-route results use OpenRouter prefill (text channel), never pooled with exact token replay.
- Facts are in the prompt; closed-book and arithmetic do not show the effect.

## Open items before 4:35 lock
- Full loops x %-ablated square (Milly, landing) → slide 6 panel.
- Surge results still landing: monitor detects false step, facts removed, recovery budget, block position, h58 full replication (200 items) → may strengthen slides 3-5.
- Exact continuation rerun after the identity-gate fix (Alan) → only if identity_match = 1.0.
