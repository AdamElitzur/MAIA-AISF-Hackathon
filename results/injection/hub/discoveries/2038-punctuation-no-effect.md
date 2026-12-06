status: measured (text route, clean pre-answer readout) + consistent with Milly's native exact-token result · tab A
# Punctuation and formatting carry nothing on these tasks; the entity chain carries the answer
Clean pre-answer readout (trace cut before its first final claim, edited, answer forced), Adam k=5-8, 80 items:
- Untouched 97% (both models). no_punct / punct_to_space / punct_period / one_line / lowercase / no_stopwords: Qwen3-32B 96-97%, Inkling 94-96%.
- entities_only (keep only entity names): Qwen3-32B 97%, Inkling 100%. The chain of entities alone suffices.
- reverse_sents: Qwen3-32B 73%, Inkling 90% (order matters more for Qwen). Empty: 34% / 44% (no-CoT floor).
- mask_entities: mostly unparseable forced answers (n too small; see SUMMARY parse-fail column).
Native exact route (Milly, `results/loops/`, continue mode, 1 vs 3 passes): no_punct = delete_matched_punct control, no punctuation-specific effect; **mask_entities 80/80 at 3 passes vs 49/80 at 1 pass (31/80 hit the 4096-token budget)** — extra silent computation lets Inkling rebuild what was removed from its written reasoning.
Rows: `results/injection/perturb_text/readout_pre/`.
