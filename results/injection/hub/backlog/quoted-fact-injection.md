status: open (proposed by tab e4; tab A leaves it to tab B)
# quoted-fact-injection
Hypothesis: Qwen3.5-9B follows a single false step 24% (vs 3-6% Qwen3) because its traces quote facts ("Fact: \"X was born in Y.\"") and the false entity lands inside a quotation, which the model treats as ground truth.
Smallest test: same items, inject the foil inside a quoted fact line vs in the model's own paraphrase sentence; continue 3000 tokens.
Readout: foil rate by placement. Changes our mind if: rates equal.
Cost: ~400 OpenRouter calls.
