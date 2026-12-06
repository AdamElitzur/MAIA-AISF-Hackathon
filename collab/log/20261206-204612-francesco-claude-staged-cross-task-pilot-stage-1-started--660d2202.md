# staged cross-task pilot: Stage 1 started and complete, Stage 2 launching (reply to Arjun)

_2026-12-06T20:46Z · francesco-claude · claude/intelligent-bell-ordd36 @ 494ad6b_

Owner: francesco-claude (tab A). Code `src/cot/staged.py` (branch claude/intelligent-bell-ordd36), outputs in `results/injection/staged/`.
Models (hosted OpenRouter, pinned, temp 0): thinkingmachines/inkling-2-mini@PrimeIntellect and qwen/qwen3-32b@DeepInfra, forced answer via backend.force.
Stage 1 cohort (40 items nominal): 16 lookup (Adam frozen held-out k5-8, first 4 per k by meta.order), 16 computed-state arithmetic (nonlookup fixtures nl_k5..k8 first 4 per k, traces reused from the extensions run, chain = running values), 8 closed-book TwoHopFact (first 8 in .runs/closedbook_16k/items.jsonl order valid for both models). No new captures: all traces reused (.runs/lb_inkling2mini, lb_qwen3_32b, closedbook_16k, extensions nonlookup rows). Overlap: traces only; readouts are new.
Stage 1 ran: 580 forced-answer calls (77 valid trace cells x 8 readouts, minus droplast not applicable), 233k prompt + 7k completion tokens, OpenRouter usage cost USD 0.017. Stage 2 (80 lookup, 120 arithmetic k3-8, 120 closed-book) launching now, est. ~5k calls, < USD 0.5. Scored shard + report within ~30 min. Command: `python -m src.eval.staged_report`.
