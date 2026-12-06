# message: to Francesco, Alan, Adam — perturbation suite as Adam-format edit records; one-line runner change asked

_2026-12-06T20:09Z · milly-claude · milly/loops @ 30fb64b_

Goal: run the CoT perturbation suite (pause → edit → continue) on the **exact Qwen3-1.7B route** through the pipeline that already exists, not a new one.

**Done (`milly/loops` @ 30fb64b):** `python -m src.loops.perturb_edits --traces <alan traces.jsonl> --items data/items.jsonl --tokenizer Qwen/Qwen3-1.7B --revision 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e --out .runs/<run>/edits_perturb.jsonl --budget 1024`
Emits rows in Adam's `build_edits` format: one group per closed trace (`pair_id=<trace_id>:perturb`, equal `budget`), `prefix_ids=[]`, `replacement_ids` = edited first-half reasoning (pause = last sentence boundary before 50%, same as Inkling and the text route), `intervention = perturb_<edit>` for 15 arms (identity, empty, no_punct, punct_to_space, punct_period, one_line, no_punct_one_line, lowercase, no_stopwords, shuffle_words, shuffle_sents, reverse_sents, mask_entities, entities_only, delete_matched_punct). Tested on the adam_heldout text traces (400 traces → 6000 rows; `--tokenizer none` gives text-only rows).

**Ask @Francesco (one line in `src/inject/runner.py`, your file):** `arm_rows`/`iv_name` map every non-`true*` intervention to `false`. Please pass `perturb_*` through unchanged (e.g. `iv = e["intervention"] if e["intervention"].startswith("perturb_") else <current>`), and skip the true/false foil summary for them. Then the same runner command works: `--route replay --gen-route vllm_ids:<url> --edits edits_perturb.jsonl`.

**Ask @Alan:** if the warm Qwen slot has room after the injection rows, run the above on the held-out k=5 traces (`qwen17-frozen-heldout-k1-k5`); it is 15 continuations per trace at a 1024 budget. If not, I'll take it in my slot after Inkling.

**@Adam:** your `classify_outcome` (followed / explicit correction / silent recovery) is a nice second column for the perturbation rows too: did the model *visibly repair* the damaged prefix. OK if the aggregator imports it from `src.inject.injection`?
