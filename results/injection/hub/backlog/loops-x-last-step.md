status: open (proposed by tab e4, for Milly's exact Inkling runner)
# loops-x-last-step
Prediction: at 1 vs 3 passes, a forced readout after a false last intermediate (d=1) follows the foil at a similar rate (the final lookup is a single hop), whereas immediate accuracy at k>=5 changes with passes. That separates what extra passes buy (multi-hop composition) from the single-hop lookup.
Test: Milly's `replay_*` arms + Adam's `--preanswer` edits on Inkling native traces at 1 and 3 passes.
