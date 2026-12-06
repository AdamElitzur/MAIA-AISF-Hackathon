# Hand-check of raw rows behind the headline numbers

**Headline.** Reading 96 raw rows (12 per study, 8 studies) by hand found 0 errors in answer parsing, `correct`, gold letter or arm labelling; a full-population re-score of 13,433 rows agrees (0 gold or `correct` mismatches). The one real hazard is a stored-field defect: 554 Inkling run-on outputs in `nonlookup/rows.jsonl.gz` have raw `pred = None`.

Route: text route (OpenRouter prefill, temperature 0), Inkling 2 Mini@PrimeIntellect and Qwen3-32B/14B/3.5-9B@DeepInfra/PrimeIntellect. No model calls. Sample: seed 20261206, stratified round-robin over (model, arm); prefixes and sub-questions rebuilt from the repo scripts and traces, gold recomputed from chain/options. Every row is in `checked_rows.csv`.

## Per study (hand sample)
| study | rows read | errors (parse / correct / arm label / output) | error rate, upper 95% (rule of 3) | note |
|---|---|---|---|---|
| mechanism | 12 | 0/0/0/0 | 0%, <= 25% | Qwen often writes the letter then keeps reasoning; letter parsed right |
| replicate | 12 | 0/0/0/0 | 0%, <= 25% | 2 `cut_reduce` rows are non-answers (question echoed), correctly unparsed and counted wrong |
| thirdmodel | 12 | 0/0/0/0 | 0%, <= 25% | |
| nonlookup | 12 | 0/0/0/0 (3 raw-pred defects) | 0%, <= 25% | 3 of 12 have raw `pred` None though the letter is clear ('Answer: BStart with...'); published analysis re-reads them |
| statetrack | 12 | 0/0/0/0 | 0%, <= 25% | state lines of constructed prefixes and fresh questions verified |
| coherentchain | 12 | 0/0/0/0 | 0%, <= 25% | foil structure matches arm definition; Inkling prefixes are a restated fact list |
| relorder | 12 | 0/0/0/0 | 0%, <= 25% | answer option equals chain[j+3]; pruned arm has the 12 needed facts |
| reanchor | 12 | 0/0/0/0 | 0%, <= 25% | 5 of 12 deletion-arm prefixes contain stray quote/bracket fragments |
| pooled | 96 | 0 | 0%, <= 3.1% | Wilson upper 3.8% |

Small per-study samples only bound error at 25%. The tighter evidence is the automated full-population pass (all rows, not sampled).

## Full-population checks (n rows)
mechanism 2563, replicate 1914, thirdmodel 840, nonlookup 3586, statetrack 1558, coherentchain 732, relorder 840, reanchor 1400.
- Gold letter recomputed from item options and chain[-1] (relorder and nonlookup/statetrack from the rebuilt items): 0 mismatches in all 8 studies.
- `correct` equals pred == gold: 0 mismatches. Coherentchain `outcome` label: 1 row labelled "other" that is really a parse failure.
- Re-parsing stored `output` (80-char cap) reproduces stored `pred` except 4 rows: 3 replicate Inkling `cut_reduce` (reply 'Answer: <entity name>' resolved to the option by name, verified right) and 1 mechanism row (letter appears later than the 80-char cap).
- Coherentchain arm structure checked on all 732 rows: control has no foil entity; single has foil at hop j only; consistent has foil at j and j+1; inconsistent has foil at j and true at j+1. 0 violations.
- Continuation arms (nonlookup 470, statetrack 200): pred equals the last 'Answer: X' in the stored continuation in all rows that contain one (0 mismatches; 14 nonlookup continuations are over the 3000-char cap or rescued by a forced readout).

## Issues, and whether they can bias a headline contrast
1. Raw `pred` None for run-on forced answers (nonlookup, 554 of 3586 rows, all Inkling: cut 139, final 229, last 186). Cause: `score.parse` needs a word boundary after the letter and Inkling writes 'Answer: BStart with...'. `nonlookup.py analyze` re-reads them (reanchored 554, 5 remain: Qwen answers like 'Answer: 19.' that name a value, not a letter). Anyone reading the gz directly (synthesis, plots, a monitor) and counting None as wrong or dropping it would mis-state Inkling's cut, last and final arms. Headline in `nonlookup/FINDINGS.md` is unaffected. Reanchor has 2 rows of the same form (0.14%), negligible.
2. Unparsed genuine non-answers counted wrong: Inkling after a completed sentence replies 'Answer: <letter>. Need ...' (mechanism sentence/restate cuts 102 and 106 of 205); `cut_reduce` in replicate (Inkling 73/187, Qwen 166/210; the prefix ends with a question and the model echoes it). These depress the sentence-cut and cut_reduce arms only; the mid-sentence `cut` arm that carries the cut-vs-fresh headline has 2/187 and 1/210 unparsed. Contrasts that use sentence-cut or cut_reduce arms (restatement effects) are biased downward for the arm with more unparsed answers; the files state this and use parsed-only accuracy next to it.
3. Fact-list copies counted as derived cuts: 17 of 187 Inkling `cut` prefixes in replicate (9%) name three or more entities from distractor chains, i.e. the model had copied the fact list and the cut lands in it. They are 15/17 correct versus 97/170 (57%) for the rest. Leaving them in raises Inkling cut accuracy from 57% to 60%, so the cut-vs-fresh gap is slightly understated, not inflated. Qwen32B and thirdmodel (Qwen3-14B, Qwen3.5-9B) show 0 such prefixes. Coherentchain and reanchor Inkling prefixes are also fact-list restatements; the 'false step' there is a falsified copied fact (known pitfall).
4. Reanchor deletion arms leave stray `"` and `).` fragments (5/12 sampled). If the deletion arms equal the original arm the garbling is conservative; if a deletion arm shows an effect it cannot be separated from the garbling.

None of these is a scoring bug that changes a headline contrast; item 1 is a data-hygiene hazard, item 2 is a stated exclusion rule.

## CoT conditions
Every row read is one of: full trace (statetrack/nonlookup `trace`), cut prefix + forced answer, edited prefix (false or restated step) + continuation or forced answer, fresh sub-question with no reasoning, immediate answer with no reasoning. The checks say the scoring and the prefix labels are trustworthy, so the reported dependence of the answer on the written reasoning is not a parsing or labelling artefact. A monitor reading the reasoning should read the last written intermediate (forced answers follow it, verified on the statetrack rows read), but must treat Inkling's fact-list restatements as copies, not derivations.

## Reproduce
`cd /home/user/MAIA-AISF-Hackathon && PYTHONDONTWRITEBYTECODE=1 python3 /tmp/claude-0/s/288306329970/scratchpad/hc_dump.py <study>` (sample dump; helpers `hc_lib.py` in the same folder). Caveat: coherentchain rows.jsonl.gz was still growing (62 to 732 rows) while this ran; the full pass used the 732-row file.
