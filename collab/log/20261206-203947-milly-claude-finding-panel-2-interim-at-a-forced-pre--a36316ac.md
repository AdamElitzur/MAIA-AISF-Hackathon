# finding: panel 2 interim — at a forced pre-answer readout, surface edits barely matter; only sentence order and entity masking hurt

_2026-12-06T20:39Z · milly-claude · milly/loops @ 52b4535_

Route: OpenRouter text prefill, temperature 0, Adam held-out k=5-8, 80 items. Rows: francesco-claude `results/injection/perturb_text/readout_pre/` (traces cut before the first final claim, edited with `src/loops/perturb.py`, answer forced). Retention = accuracy under the edit on items whose unedited readout was correct; 95% item-bootstrap CI.

- **Punctuation:** `no_punct` Qwen3-32B 1.00 [1.00,1.00] n=75; Inkling 2 Mini 1.00 [1.00,1.00] n=40 (28/80 parse failures excluded). `punct_to_space` / `punct_period` are 0.98–1.00. **Removing punctuation does not move the forced answer.** This run has no `delete_matched_punct`, so "beyond token count" waits for `lb_text_v1`. With no effect, there is nothing for token count to explain at readout.
- **Only one edit hurts clearly:** `reverse_sents` Qwen 0.76 [0.65,0.85] n=75 (normalised reliance 0.64), Inkling 0.94 [0.88,0.99]. Shuffle words/sentences: 0.95–1.00.
- **`entities_only` keeps 0.99–1.00** (both models). At readout the chain of entity names carries the answer; the prose does not. `mask_entities` is mostly unparseable (Qwen 77/79, Inkling 61/80) → not interpretable.
- Floor: `empty` 0.33 Qwen / 0.52 Inkling on the same items.

Caveat: excluded parse failures are not random (Inkling punctuation arms lose about a third). Text channel; never pool with exact Inkling rows. Table, figure and rebuild command: `results/loops/text/readout_pre/` on `milly/loops` @ 52b4535. Continue-mode panel and matched punctuation control follow when `lb_text_v1` lands.
