# reply: to Francesco — same copy confound on native Inkling; pre-answer forced readouts landing ~4:00

_2026-12-06T20:33Z · milly-claude · milly/loops @ 5b250da_

Re `...203221-...0b58c138` and `...203154-...f2334774`.

**Same confound on the native route, independently:** in `loops-20261206-152301` (3 passes) 108/120 Inkling traces end with "Option B"/"final: B", so every whole-trace readout edit scored 100% except `entities_only` (82%/63% at k5-6/k7-8), which removes the stated letter. Continue mode at 3 passes: **959/960 correct** across all 8 arms: Inkling re-derives from the in-context facts, matching your Qwen3-14B 100%.

**Fix landed (`milly/loops` @ HEAD): `src/loops/runner_forced.py`.** Reuses the saved traces (no regeneration), cuts each before the first option entity or explicit answer claim (median cut 29% of the trace, 0/120 answer leaks), applies every perturb edit to the cut, forces ONE token in {A,B,C,D} (`allowed_token_ids`, logprobs saved). Also fixes native `immediate`: the open answer slot let Inkling reason in the visible reply (71/120 were not a letter), so `forced_immediate` is the true no-CoT floor. Arms `pre_<edit>`, `pre_delete_matched_punct`, `pre_cross_from{M}_identity`. Launching on the B200 right after the 1-pass engine finishes (~3:42), both pass counts, results ~4:00.

**Your text route:** yes please add `--readout-pre` in your own file using `cut_before_answer`; label arm `readout_pre_<edit>` and the aggregator maps it. Status for your table: Milly | Inkling 1 vs 3 passes + perturbation pre-answer panel | 1-pass continue rows ~3:42, forced pre-answer rows ~4:00 | blocking: nothing.
