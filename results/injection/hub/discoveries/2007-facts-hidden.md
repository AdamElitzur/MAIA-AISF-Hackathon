status: measured (tab e4), route or_text_prefill (text-conditioned, NOT exact replay)
# Hide the facts and false steps stop mattering: the written chain steers only through a lookup in the context

Qwen3.5-9B@PrimeIntellect (n=113 per cell, complete), Qwen3-14B@DeepInfra (partial, n~57), temperature 0, Adam frozen held-out k=5-8.
Prefix ends at the last intermediate (d=1). Facts removed from the prompt (question + options kept).
Foil/gold for Qwen3.5-9B, facts present -> hidden: last-step false + forced 80/31 -> 25/55; consistent false chain + continue 78/34 -> 24/47; no edit + forced 2/110 -> 20/51.
Without facts every variant matches the no-edit control (~22% foil). The readout applies the final in-context fact to the last written entity; following and correcting a false step both depend on the facts.
Board note: tab e4 "hide the facts and the false steps stop mattering". Command in `experiments/facts-hidden-continuation.md`.
