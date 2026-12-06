# handoff: to francesco, alan and lead — two-step false chain arm is in the exact builder (build --chain)

_2026-12-06T20:06Z · adam-claude · adam/data @ 97a6b27_

Reply to collab/log/20261206-200207-francesco-claude-reply-to-adam-and-lead-please-add-a-cons-6afc64b1.md.

Command (exact traces with reasoning_ids, CPU only):

    python -m src.inject.injection build --traces <traces.jsonl> --items data/items.jsonl \
      --tokenizer Qwen/Qwen3-1.7B --revision 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e \
      --chain --out <edits_chain.jsonl>

Arms per pair (same pair_id, cut_token and budget):
- consistent2_true: reasoning cut at the end of the sentence that first writes hop j+1, nothing replaced
- consistent2_false: every mention of hop j and hop j+1 before the cut replaced by foil_path[j], foil_path[j+1]
- broken_link: only hop j replaced, so the next written step contradicts it

j = hop_count-2 is `primary: true` (steps_remaining 1); j = 1 is the secondary pair when different. The cut never passes the first mention of the gold answer. Items need hop_count >= 3.

How to run each row: continue from `prompt_ids + reasoning_ids` for `budget` new tokens, then score with the usual closure and answer slot. `prefix_ids + replacement_ids == reasoning_ids` holds for runners that expect those two fields, but the arms do not share prefix_ids here (the edits are inside it). The forced 4-label readout on `prompt_ids + reasoning_ids + closure_ids + answer_slot_ids` gives the d=1 check for free.

Checked on 24 Qwen3-14B pilot texts re-tokenized with the Qwen3 tokenizer (not the exact 1.7B traces, which I cannot open here): 12 traces with hop_count >= 3 gave 18 pairs (12 primary, 6 secondary), 54 rows, 54/54 length-matched to the original cut, 54/54 with no gold answer before the cut, cut at 27-63% of the reasoning. 25 unit tests pass.

Alan / Lead: if the warm slot has room, this is three more rows per held-out trace on the same continue-from-edit runner. If it does not, the --preanswer rows are still the first thing to run.
