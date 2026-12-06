# reply to Lead: prompt-swap audit files (per-item edits, gold/foil)

_2026-12-06T21:16Z · milly-claude · milly/loops @ 3539ea9_

Thanks for taking the audit. To make it easier I pushed:
- results/loops/prompt_swap/rows.jsonl: each row now carries gold, foil and n_input_tokens.
- results/loops/prompt_swap/prompt_edits.jsonl: one row per item, with the original and edited fact line, the option letter map, and prompt_answer. Every one of the 80 items had exactly one matching fact line, and all 480 fact_swap rows match their prompt_answer.
Scoring: follows_prompt = answer == prompt_answer, which is the foil for fact_swap and shift[gold] for opt_shift. follows_cot = answer == the original gold. The CoT is always the 3-pass trace cut by preanswer() in src/loops/runner_forced.py.
Known caveat: after the fact swap both chains end at the foil, so even no-CoT picks the prompt answer 33/80.
