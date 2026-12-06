status: open
# facts-hidden-continuation
Remove the facts from the prompt when continuing after the false step (keep question + options + edited CoT). If correction comes from re-reading the context, the foil rate should jump toward the pre-answer level. Smallest test: Adam k=5-8, Inkling + Qwen3-32B, 40 anchors each. Readout: foil rate with vs without facts, four-way outcomes.
