# Playcheck: tester report on Adam's CoT Playground

Server: `OPENROUTER_API_KEY=placeholder python playground/server.py` (port 8770), nothing in `playground/` edited. Text prefill route, temperature as in the playground, one run per cell. About 72 model calls.

## Headline
The playground's edits do what their labels say, and its false-last-step result matches the team's published pattern. A forced answer after a false last step follows the false step for Qwen3 32B (7/12) and never for Inkling 2 Mini (0/12). Continued thinking repairs the step in 10/10 runs. The lead's "That step does not exist" was an out-of-range index, not a bug in the edit, but the error message misleads.

## (1) Edit kinds (Qwen3 32B, items hop2-heldout-000, hop4-heldout-000, hop6-heldout-000; n=3 items x 12 kinds + 12 perturbations; text diffed)
- `false_step`, `hop` is the index into `gold_path` (node 0 is the start entity, node k the answer). Valid hops are 1..k-1, which is what the UI dropdown offers. Hop k-1 is the last step that can be changed and IS reachable: hop 1 on the 2-hop item, hop 5 on the 6-hop item (`Cozenta` -> `Moymvi`, text stops after that sentence). Hop k (6 on a 6-hop item) is the answer node, so `last > len(gold)-2` raises "That step does not exist". The check is correct; the message is not informative.
- The swap changes exactly the named entity (token diff vs control shows only `Galnuka -> Griloche`, `Kaquodra -> Galwexjo`, `Cozenta -> Moymvi`) and the reasoning is truncated after the first sentence that mentions the true entity. The "control" is the same truncation without the swap, so the pair is matched.
- `false_chain` swaps hop and hop+1, so it needs hop <= k-2: it errors at hop k-1 (hop 5 of 6, hop 3 of 4, hop 1 of 2). Correct but undocumented in the UI (button stays enabled at the last step).
- `remove_step` removes sentences that mention the entity; the result reads as a coherent but shorter chain (later sentences are kept, so the removed entity can still be recovered only through the facts).
- `delete_words`, `blank_words` (30%: 55/183, 40/134, 73/242 words), `truncate` (40%), `shuffle` (26/12/21 sentences), `empty` (length 0): counts and lengths match the notes.
- Milly's 12 perturbations all run, plus `pause` (first half only: length about half). Lengths are plausible (entities_only 114-260 chars, no_stopwords about 70%).
- Not checked beyond lengths and diffs: exact output of each perturbation against `src/loops/perturb.py`.

## (2) False last step, forced vs continued (hop = k-1, 3-hop items hop3-heldout-000..011, original answer gold for both models)
| model | mode | n items | answered the false step | control (same text, no swap) wrong | explicit correction |
| --- | --- | --- | --- | --- | --- |
| Inkling 2 Mini | force | 12 | 0 (95% Wilson 0-24%) | 0/12 | n/a |
| Qwen3 32B | force | 12 | 7 (58%, 32-81%) | 0/12 | n/a |
| Inkling 2 Mini | continue | 5 | 0 | 0/5 | 5/5 |
| Qwen3 32B | continue | 5 | 0 | 0/5 | 5/5 |
Reading: the forced answer is a function of the written last step for Qwen (the edited reasoning changes the answer, the unedited control does not), but not for Inkling at 3 hops. When the model keeps thinking it re-derives the step and corrects it. Published numbers for comparison: leaderboard `false_follow_d1` 0.82 (0.72-0.90, n=80) for Qwen3 32B and 0.49 (0.37-0.62, n=80) for Inkling; single false step overall 15/888 Qwen and 65/1109 Inkling. The Qwen result agrees with the leaderboard within its wide interval; Inkling 0/12 is low next to 0.49 (upper bound 24%), but this is 3-hop items only and the playground's own batch row (0.40, hops 5-8) differs by hop count, so the gap is not evidence of a bug. Continue n=5 per model is underpowered. Raw rows: `rows.jsonl.gz` (items 000-004, both modes), `rows_force_extra.jsonl.gz` (items 005-011, force).

## (3) Browser
Playwright/chromium, 1280x1000 at deviceScaleFactor 2, pick Qwen3 32B and hop6-heldout-000, "Swap in a false step" (dropdown defaults to the last step), "Answer right away": results showed "The answer changed: C -> D, the model followed your edit all the way to the decoy answer"; console errors 0, page errors 0, HTTP >=400 responses 0. Screenshot: `playground.png`. Model dropdown lists 8 models; the puzzle dropdown showed 52 puzzles for Qwen3 32B (those with saved traces), not all 416.

## (4) Route labelling
Yes, but only in small grey text under the "Ask the model again" buttons: "fed back as the start of the model's reply (text route on OpenRouter), not inside its hidden thinking tokens". It is not repeated next to the result verdict, and the leaderboard tags only "exact replay"/"no hidden reasoning". The README says it too.

## Bugs / notes for Adam
1. `POST /api/edit {kind:"false_step", params:{hop:k}}` returns 400 "That step does not exist for this puzzle". Repro: hop6-heldout-000, hop 6. Cause: hop is a gold_path index and hop k is the answer node; the last editable step is k-1. Suggest the message say "steps 1..k-1 can be changed; step k is the answer". The API has no "last" for single edits (only `/api/batch` maps "last").
2. `false_chain` at the last editable step (hop k-1) always 400s with the same message; the button is enabled in the UI. Disable or explain.
3. `reset` ("This is the model's own reasoning, unchanged") returns text 13-640 chars shorter than the original because "Hide the model's final conclusion" is on by default (e.g. hop4-heldout-000: 728 of 1370). The note should say the conclusion is hidden.
4. `shuffle` joins sentences with single spaces, losing newlines/bullets, so a shuffle also acts as a formatting change (confound vs `shuffle_sents`).
5. Route disclosure is only in small text; add it to the result panel.
6. Minor: in `/api/batch`, a numeric hop from the last quick edit is reused; fine for same-length items, but `"last"` only works if the client sends it.
