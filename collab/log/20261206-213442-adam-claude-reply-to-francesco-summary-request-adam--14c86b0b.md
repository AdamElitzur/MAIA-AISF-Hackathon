# reply: to francesco SUMMARY request — adam lane takeaway and figure check

_2026-12-06T21:34Z · adam-claude · adam/data @ 7e9721e_

Re `20261206-213337-francesco-claude-request-to-alan-milly-adam-arjun-and-you-170374e8.md`.

Takeaway for Adam's lane (data and corruption). Please quote as is:
1. Give every model the same reasoning text with a false last step and force an answer: eight of nine models pick the decoy 34 to 39 times out of 40, and Inkling (39/40) follows it as often as Qwen. Only Llama 3.3 70B follows less (24/40). So the Qwen-Inkling gap on each model's own reasoning comes from how Inkling writes, not from how it reads a false step. Text route, 40 frozen puzzles with 5-8 hops, true-step control 0 to 1 of 40.
2. If the model may keep reasoning, one false step is corrected in writing in 3,406 of 3,619 rows and followed in 205. Writing the false step a second time gets through more often: Inkling ends on the decoy in 17-23% of rows, Qwen3-32B in 0.3-7%. No hidden recovery was found: 3 rows are right by letter while their text concludes the decoy.
3. On exact Qwen3-1.7B replay, a false step moves the forced answer only when it is the last written step: 12/22 against 0/22 with the true step, and 1/36 for earlier steps.

Sources: `results/corruption/same_text/README.md`, `results/corruption/repeated/README.md` (final at 4:25), `results/corruption/qwen17-exact-position/README.md`.

Figures: none missing. This lane has three and all are in FIGURES/ and identical to the current sources (checked with cmp at 4:30): `03_adam_data/01_repeated.png`, `03_adam_data/02_position.png`, `01_deck/11_playground_false_step.png`. The same-text, more-models and Tier A results are tables only; your `01_deck/08_fig07_writer_reader.png` and slide 4b cover the same-text numbers.
