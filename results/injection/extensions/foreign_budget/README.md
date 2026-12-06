# Cross-model continuation under a 64-token budget

Run `foreign-budget-inkling-qwen-20261206` compares written Inkling 2 Mini and Qwen3-32B prefixes as inputs to the same Qwen3-32B reader. Both writers have correct archived traces for every item. This text-prefill pilot measures whether Qwen can use a foreign written prefix on matched synthetic lookup puzzles.

The table and figure are generated from the [sanitized rows](rows.jsonl). [Paired contrasts and token counts](summary.json) and the [frozen cohort with exact masks and hashes](cohort.json) are also available.

All 168 planned cells completed across 12 items. There were 167 parsed forced answers and one parse failure in Inkling random deletion at budget 0. DeepInfra served all 252 analysis calls and reported zero hidden reasoning tokens.

| Source prefix | Condition | 0-token continuation | 64-token continuation |
| --- | --- | ---: | ---: |
| Inkling | Intact | 8/12 | 12/12 |
| Inkling | Tail 25% | 3/12 | 12/12 |
| Inkling | Random 25% | 6/11 | 11/12 |
| Qwen | Intact | 8/12 | 11/12 |
| Qwen | Tail 25% | 3/12 | 8/12 |
| Qwen | Random 25% | 8/12 | 11/12 |
| None | Empty | 3/12 | 4/12 |

At 64 tokens, intact Inkling exceeded empty by 66.7 percentage points (paired 95% bootstrap interval [41.7, 91.7]) and intact Qwen by 8.3 points ([0.0, 25.0]). The intact Inkling gain from 0 to 64 tokens was 25.0 points larger than the empty-prefix gain ([0.0, 50.0]). The foreign-prefix and empty conditions are consistent with transfer of useful written information on this selected task; their continuation requests differ in whether they include an assistant-prefill message. Source traces differ in length, wording, and how the chain is written, so the source comparison does not isolate any of those factors or measure similarity of internal representations.

At 64 tokens, 82/84 continuations reached the cap. The other two, both with intact Inkling, stopped at 60 tokens. The continuation named the gold option entity in 11/12 intact Inkling and 2/12 intact Qwen cells, with explicit answer/option cues in 6/12 and 0/12, respectively. The forced readout can therefore recover an answer already expressed in a continuation. Forced answer calls reached their 16-token cap in 123/168 cells. In all 167 parsed cells, the first recognizable answer letter agreed with the reported prediction.

Intact Inkling cuts had median length 76.5 words, 461.5 characters and 111 Qwen tokens. Intact Qwen cuts had median length 142 words, 791 characters and 201.5 Qwen tokens. The tail and random masks removed 24.27–25.00% of local Qwen tokens for Inkling and 24.53–25.00% for Qwen before re-encoding. DeepInfra reported median continuation-prompt lengths of 602.5 tokens for intact Inkling, 677.5 for intact Qwen and 495.5 for empty. These provider counts include the question and hosted template.

![Accuracy by writer, prefix and continuation budget](accuracy.png)

## Protocol

- The frozen benchmark archive supplies 20 candidate held-out items at each of 5–8 hops. Of 80 candidates, 47 had eligible cuts from both writers. Select the first four eligible items in manifest order at each of 6–8 hops. The cut ends at the first mention of the node exactly three hops before the answer and requires ordered first mentions of all intermediate nodes up to the cut and the start entity before the first intermediate. Screen out any downstream gold-chain node, option entity, or explicit option/answer label before the cut. A text review of the 24 chosen writer–item prefixes checked that they link the start entity to the relevant intermediates in chain order. Hop 5 supplied no matched clean cuts. Its superficially clean Inkling prefixes ended in disconnected fact listings that lacked the start entity before the first intermediate.
- Inkling 2 Mini wrote its archived traces through PrimeIntellect. Qwen3-32B wrote its archived traces through DeepInfra. The model revisions, Inkling tokenizer revision, and hosted provider template are unreported. The same original question, facts and options go to the reader on every arm. Qwen3-32B at DeepInfra is pinned with fallback disabled, temperature 0, seed 0 and hidden reasoning disabled. The [gate](gate.json) verifies distinct strings supplied only through assistant prefill and provider-reported caps of 3 and 64 completion tokens.
- Keep the intact pre-answer cut, delete the last ⌊0.25 × tokens⌋ tokens, delete the same number of uniformly sampled token indices with a fixed per-writer/item seed, or provide no prefix. Deletion uses the published Qwen3-32B tokenizer for both writers. Decode the surviving token IDs to text for the API, then measure local re-encoding and report the observed API prompt token counts. Word, byte and character lengths are recorded for each arm. The empty control is shared because it carries no source text. Its continuation request contains only the user message, while text arms also carry a final assistant-prefill message.
- With a budget of 0, directly force the answer using the same assistant-prefill suffix as the existing hosted runner. With a budget of 64, generate bounded visible continuation text, append that text to the prefix, and apply the same forced-answer suffix. Always force an answer, including after caps and after continuations that emit a final answer. The readout allows up to 16 completion tokens. Parse letter answers using the existing scorer without a fallback from entity names. Rows retain provider and finish reasons, usage, and whether the continuation already mentioned an option entity or explicit answer/option cue. A start-entity mention is a text flag and can occur during a recap.
- Report accuracy among parsed answers and keep parse failures, missing cells and cap hits visible. Paired estimates use items with parsed answers in all cells of a given contrast, with 5,000 percentile-bootstrap resamples of whole items and seed 20261206. Intervals are descriptive for this small selected cohort. A zero-width interval can reflect identical observed paired outcomes.

## Reproduction

Run from the repository root with Python packages `tokenizers` and, for the plot, `matplotlib`.

```bash
mkdir -p .runs/foreign_budget
curl -fsSL https://huggingface.co/Qwen/Qwen3-32B/resolve/main/tokenizer.json \
  -o .runs/foreign_budget/qwen3-32b-tokenizer.json
python -m src.cot.ext.foreign_budget freeze --tokenizer .runs/foreign_budget/qwen3-32b-tokenizer.json
python -m src.cot.ext.foreign_budget analyze --rows results/injection/extensions/foreign_budget/rows.jsonl --figure
```

For a fresh hosted run with `OPENROUTER_API_KEY` in the environment or ignored `.env`, use the following commands in a fresh checkout or after moving the previous raw rows to a different path.

```bash
python -m src.cot.ext.foreign_budget probe
python -m src.cot.ext.foreign_budget run
python -m src.cot.ext.foreign_budget analyze --figure
```

The full manifest with prefill text and raw response text stays under the ignored `.runs/foreign_budget/` directory. The sanitized rows preserve everything needed for the reported counts and paired contrasts. The public tokenizer SHA-256 is `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`.
