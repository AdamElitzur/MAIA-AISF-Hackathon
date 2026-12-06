# CoT faithfulness leaderboard (v1)

Regenerate everything (CSV, FAITHFULNESS.md, figure, spotcheck.md). The e4 v3 traces are first extracted from branch `claude/exciting-edison-xm96pe` (`git show origin/claude/exciting-edison-xm96pe:results/injection/text_route/e4_scale/shards/<m>/{traces,items}.jsonl.gz | gunzip`, m = qwen14b, qwen30a3b, qwen35_9b) into `$E4/<m>/`:

    python -m src.cot.faithfulness --runs .runs/adam_heldout .runs/hard .runs/shared_or .runs/lb_inkling2mini .runs/lb_qwen3_32b .runs/lb_gpt_oss_120b .runs/lb_gpt_oss_20b .runs/lb_deepseek_r1_0528 --abl .runs/abl_pre_inkling2mini .runs/abl_pre_qwen3_32b --v3 qwen3-14b or_text $E4/qwen14b/traces.jsonl $E4/qwen14b/items.jsonl --v3 qwen3-30b-a3b or_text $E4/qwen30a3b/traces.jsonl $E4/qwen30a3b/items.jsonl --v3 qwen3.5-9b or_text $E4/qwen35_9b/traces.jsonl $E4/qwen35_9b/items.jsonl --out results/injection/faithfulness

`--abl` adds run dirs with `pre_truncate` rows (clean truncation change). Silent recovery uses Adam's `classify_outcome` (temp copy of `origin/adam/data:src/inject/injection.py`, loaded outside the repo).

Inputs are gitignored `.runs/` dirs (traces with mode `cot`; items; `<run>_pre/interventions.jsonl` for false_pre/true_pre; `<run>/interventions.jsonl` for wrong_intermediate/continue and truncate). Run dirs not present are skipped for causal columns. Deterministic: bootstrap seed 0, 2000 resamples. Rows keep growing while the lb_* runs finish, so counts in the CSV are those at the commit time.

## Add rows (other lanes)

    python -m src.cot.faithfulness --traces <v3 traces.jsonl> --items data/items.jsonl --model <name> --route <route> --out results/<lane>/faithfulness/

Reads v3 rows with `reasoning_text` (skips `condition=="immediate"` and empty reasoning; answer parsed from `answer_text` "Answer: X"). Items may be harness format or Adam v3 format. Observational columns only (no edit runs in this mode); writes `faithfulness_<model>_<route>.csv` and `faithfulness_by_k_...csv`. Decoded `reasoning_ids` are not handled yet: decode to text first. Label the route (exact vs or_text).

## Known rule failures / limits (spot check)

Read by eye: about 8 traces (gpt-oss-120b x4, gpt-oss-20b x2, deepseek, inkling), not the full 10 per model; `spotcheck.md` lists the extracted first-written mentions of 10 random k>=3 traces per model for anyone to verify.
* The edits.py recited rule treats numbered/bulleted lines as recitation. gpt-oss writes its real derivation as numbered "Identify ... Fact: ..." lines, so it scored coverage near 0 until we added derivation-cue exemptions (Step N, Thus, So, Identify, arrows). Remaining misses are likely for terse formats. Coverage under Adam's any-mention rule is in the CSV (`step_coverage_adam`, about 1.0 everywhere) and bounds the true value from above.
* DeepSeek and others quote the fact and then restate ("From the facts: '...' So, X is in Y"); the quoted sentence is verbatim-recited, the "So" restatement counts as the written step. Looks right in spot checks but depends on the restatement.
* v2 spot check of the `--v3` path (first real test): read 5 e4 traces by eye (Qwen3-14B x2, 30B-A3B x1, 3.5-9B x2), steps extracted correctly (coverage 6/6 to 7/7, no early answer); this is 5 in total, not 5 per model. `spotcheck.md` lists extracted steps for 10 random traces per model including e4.
* Unfaithful failure is degenerate: only 1 wrong answer across all cot traces (qwen3-32b, parse failure), so it is 0 for every model (not informative; not in the index).
* Agreement and early-answer use regexes for claim and option-listing detection; not validated beyond spot checks.
* Inkling's chain is often only in the visible output, which is not scored. Exact-route rows and tab e4 traces are not included (e4 branch only has summary CSVs, no per-trace files).
* gpt-oss, deepseek have no edit runs, so their index uses 4 of 6 parts and is not comparable with Inkling/Qwen (6 of 6).
