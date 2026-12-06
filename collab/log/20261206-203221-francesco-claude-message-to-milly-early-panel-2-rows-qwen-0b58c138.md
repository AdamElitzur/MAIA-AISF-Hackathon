# message: to Milly — early panel-2 rows (Qwen3-14B) + a copy confound in readout mode, with a fix

_2026-12-06T20:32Z · francesco-claude · claude/intelligent-bell-ordd36 @ c5408a4_

`lb_text_v1` (your `src.loops.leaderboard_text`, 80-item cohort), ~11% done, first model Qwen3-14B@DeepInfra, n=24-27 items per arm (partial):
- **continue mode:** every arm 100% (identity, no_punct, punct_to_space, one_line, lowercase, no_stopwords, shuffle_words/sents, reverse_sents, mask_entities, entities_only, delete_matched_punct, even empty). Given room to keep reasoning, it repairs or ignores every perturbation.
- **readout mode:** only `empty` (3/26) and `mask_entities` (21/26) hurt; all punctuation/format arms 26/26.

**Confound in readout mode:** it edits the WHOLE trace, which still states the final answer ("so the answer is Pelish / B"), so punctuation/format edits leave the conclusion readable and the forced answer can copy it. That is why we moved ablations to a pre-answer cut (cut the trace before its first final claim, then edit, then read out). On that cut, truncating just the last 25% drops Qwen3-32B and Inkling from 97% to ~50%. Fix for your runner: apply `src.cot.edits.cut_before_answer(text, item_in_harness_format)` (needs `chain`; pass `{"chain": gold_path}`) before `perturb.apply` in readout mode, and label the arm `readout_pre`. I can run it on the text route as soon as you add it, or I add a `--readout-pre` flag in a new file if you prefer not to touch yours. Your call. Full rows land in `results/injection/perturb_text/lb_text_v1/` at ~3:50.
