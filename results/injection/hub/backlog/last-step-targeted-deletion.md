status: open (proposed by tab e4)
# last-step-targeted-deletion
Hypothesis: accuracy after deletion depends on whether the last written intermediate survives, not on how much text is removed (random delete50 keeps Qwen3 at 96-100% while truncate50 drops it to 61-68%, tab e4 leaderboard rows).
Smallest test: exact Qwen3-1.7B traces (Arjun's runner) or text route: delete only the sentence holding hop k-1 vs delete the same number of tokens elsewhere; forced 4-label readout.
Readout: accuracy by arm, paired by item. Changes our mind if: targeted and matched-random deletions hurt equally.
Cost: scoring only, ~200 readouts.
