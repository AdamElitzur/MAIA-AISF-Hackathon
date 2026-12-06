status: done (tab e4): see discoveries/2012-context-pointer-swap.md
# context-pointer-swap
Hypothesis (from facts-hidden): the answer is computed by applying the last in-context fact to the last written entity. Then swapping the final fact in the prompt (gold chain's last entity -> foil answer) with an unedited true CoT should move the answer to the foil as strongly as a false last step does.
Test: `src/cot/chain_edits.py --variants ctx_swap,true2 --positions last --out-name chains_ctx.jsonl`.
Readout: foil rate forced and continue. Changes our mind if: the model keeps gold with the swapped context, i.e. the true chain overrides it.
