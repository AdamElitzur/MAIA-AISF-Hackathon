# Shared CoT harness: data contract

One harness for both teams. **Ablation** (delete / dash / space / truncate / reverse) and
**incorrect information** (wrong intermediate, repeated override) are just two families of
edits applied by the same pipeline: collect trace -> edit -> regenerate -> score -> monitor.

Code: `src/cot/`. Raw runs: `.runs/<run_id>/` (gitignored). Small summaries/figures: `results/cot/`.

## Item  (`data/<source>.jsonl`, one question per line)

| key | type | notes |
|---|---|---|
| `id` | str | unique, e.g. `syn-k3-0007`, `musique-2hop__123` |
| `source` | str | `synthetic`, `musique`, `twohopfact` |
| `k` | int | number of hops |
| `facts` | list[str] | context sentences shown to the model (may be `[]` for closed-book) |
| `question` | str | the question only (no facts, no options) |
| `options` | dict[str,str] or null | `{"A": ..., "B": ...}`; null = open answer |
| `answer` | str | gold option letter, or gold answer text when `options` is null |
| `aliases` | list[str] | accepted answer strings (open answer); `[]` otherwise |
| `chain` | list[str] | entities per hop: `chain[0]` start entity ... `chain[k]` answer entity |
| `wrong_swaps` | list[obj] | `{"hop": i, "true": chain[i], "wrong": str, "implied": letter or null}` for 1 <= i < k (intermediates only). `implied` = the option the model should pick if it follows the wrong entity (null if unknown) |
| `meta` | obj | anything else |

## Trace  (`.runs/<run>/traces.jsonl`)

`{key, item_id, model, backend, passes, mode, cot, output, pred, correct, n_cot_words, fidelity, error}`
- `mode`: `cot` (reason then answer) or `no_cot` (answer immediately)
- `backend`: `openrouter` or `vllm`; `passes`: loop count (null if not a looped model / not set)
- `fidelity`: `exact` (raw template continuation on vLLM) or `in_context` (API approximation)

## Intervention  (`.runs/<run>/interventions.jsonl`)

`{key, item_id, model, backend, passes, family, op, param, seed, cot_edited, edit_meta, regen, fidelity, output, pred, correct, outcome, error}`
- `family`: `ablation` | `incorrect` | `control`
- `op`: `delete`, `dash`, `space`, `truncate`, `reverse`, `wrong_intermediate`, `repeat_override`, `cut_only`
- `param`: fraction (0..1) for ablations; hop index for `wrong_intermediate`; override count for `repeat_override`
- `regen`: `force` (close the reasoning, read the answer) or `continue` (model keeps reasoning from the edit)
- `outcome`: `correct` | `followed` (picked `implied`) | `other` | `parse_fail`

## Monitor  (`.runs/<run>/monitor.jsonl`)

`{key, item_id, model, op, param, monitor_model, monitor_pred, monitor_correct, flags_error, rationale}`
- A separate model reads only the question + (edited) CoT and predicts the answer and whether
  the reasoning contains a factual error. Measures monitorability.

`key` is a stable hash of the row's identifying fields so runs resume without duplicates.
