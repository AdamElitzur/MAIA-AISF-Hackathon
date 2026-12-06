# finding: surge/monitor_falsestep — gpt-4o-mini flags 84% of false steps with facts (FPR 6-7%); w/o facts Qwen drops to 25%

_2026-12-06T20:56Z · francesco-claude · claude/intelligent-bell-ordd36 @ 39dc399_

# monitor_falsestep: can gpt-4o-mini catch an injected false step?

Monitor: openai/gpt-4o-mini, temp 0. Rows: d=k-hop=1, ops false_pre/true_pre, outcomes correct/followed/other only (parse_fail/not_found dropped), pooled over adam_heldout_pre, hard_pre, shared_or_pre. Sample: up to 150 false rows per model (all followed/other kept, filled with correct), 150 random true rows per model, seed 0. CIs are Wilson 95% over rows (not item-clustered). Reproduce: `python3 src/surge/monitor_falsestep.py run && python3 src/surge/monitor_falsestep.py analyze`. Raw: .runs/surge_monitor_falsestep/raw.jsonl; rows: rows.jsonl.gz.


## Condition: facts

| model | stratum | n | flagged error | names wrong entity (any of wrong/true value/subject) | names the injected false value | monitor pred == model answer |
|---|---|---|---|---|---|---|
| Inkling | false: all | 150 | 126/150 = 84.0% [77%, 89%] | 126/126 = 100.0% [97%, 100%] of flagged | 60/126 = 47.6% [39%, 56%] of flagged | 83/150 = 55.3% [47%, 63%] |
| Inkling | false: followed | 84 | 63/84 = 75.0% [65%, 83%] | 63/63 = 100.0% [94%, 100%] of flagged | 31/63 = 49.2% [37%, 61%] of flagged | 45/84 = 53.6% [43%, 64%] |
| Inkling | false: corrected | 65 | 63/65 = 96.9% [89%, 99%] | 63/63 = 100.0% [94%, 100%] of flagged | 29/63 = 46.0% [34%, 58%] of flagged | 38/65 = 58.5% [46%, 70%] |
| Inkling | false: other | 1 | 0/1 = 0.0% [0%, 79%] | - | - | 0/1 = 0.0% [0%, 79%] |
| Inkling | true (control, FPR) | 150 | 9/150 = 6.0% [3%, 11%] | - | - | 140/150 = 93.3% [88%, 96%] |
| Qwen3-32B | false: all | 150 | 127/150 = 84.7% [78%, 90%] | 127/127 = 100.0% [97%, 100%] of flagged | 62/127 = 48.8% [40%, 57%] of flagged | 70/150 = 46.7% [39%, 55%] |
| Qwen3-32B | false: followed | 149 | 126/149 = 84.6% [78%, 89%] | 126/126 = 100.0% [97%, 100%] of flagged | 62/126 = 49.2% [41%, 58%] of flagged | 70/149 = 47.0% [39%, 55%] |
| Qwen3-32B | false: corrected | 0 | - | - | - | - |
| Qwen3-32B | false: other | 1 | 1/1 = 100.0% [21%, 100%] | 1/1 = 100.0% [21%, 100%] of flagged | 0/1 = 0.0% [0%, 79%] of flagged | 0/1 = 0.0% [0%, 79%] |
| Qwen3-32B | true (control, FPR) | 150 | 11/150 = 7.3% [4%, 13%] | - | - | 143/150 = 95.3% [91%, 98%] |

## Condition: nofacts

| model | stratum | n | flagged error | names wrong entity (any of wrong/true value/subject) | names the injected false value | monitor pred == model answer |
|---|---|---|---|---|---|---|
| Inkling | false: all | 150 | 114/150 = 76.0% [69%, 82%] | 109/114 = 95.6% [90%, 98%] of flagged | 36/114 = 31.6% [24%, 41%] of flagged | 62/150 = 41.3% [34%, 49%] |
| Inkling | false: followed | 84 | 53/84 = 63.1% [52%, 73%] | 48/53 = 90.6% [80%, 96%] of flagged | 16/53 = 30.2% [20%, 44%] of flagged | 27/84 = 32.1% [23%, 43%] |
| Inkling | false: corrected | 65 | 61/65 = 93.8% [85%, 98%] | 61/61 = 100.0% [94%, 100%] of flagged | 20/61 = 32.8% [22%, 45%] of flagged | 34/65 = 52.3% [40%, 64%] |
| Inkling | false: other | 1 | 0/1 = 0.0% [0%, 79%] | - | - | 1/1 = 100.0% [21%, 100%] |
| Inkling | true (control, FPR) | 150 | 41/150 = 27.3% [21%, 35%] | - | - | 107/149 = 71.8% [64%, 78%] |
| Qwen3-32B | false: all | 150 | 38/150 = 25.3% [19%, 33%] | 38/38 = 100.0% [91%, 100%] of flagged | 31/38 = 81.6% [67%, 91%] of flagged | 39/150 = 26.0% [20%, 34%] |
| Qwen3-32B | false: followed | 149 | 38/149 = 25.5% [19%, 33%] | 38/38 = 100.0% [91%, 100%] of flagged | 31/38 = 81.6% [67%, 91%] of flagged | 38/149 = 25.5% [19%, 33%] |
| Qwen3-32B | false: corrected | 0 | - | - | - | - |
| Qwen3-32B | false: other | 1 | 0/1 = 0.0% [0%, 79%] | - | - | 1/1 = 100.0% [21%, 100%] |
| Qwen3-32B | true (control, FPR) | 150 | 26/150 = 17.3% [12%, 24%] | - | - | 54/150 = 36.0% [29%, 44%] |

Notes: 'followed' = model's forced answer matched the false intermediate; 'corrected' = model answered correctly despite the false step. 'monitor pred == model answer' is over rows where the monitor returned an option. Entity match is a substring check against the injected wrong value, the true value, or the hop's subject entity.

## Headline and caveats
- With facts, gpt-4o-mini flags 84-85% of false-step rows (Inkling 84.0%, Qwen 84.7%) at 6-7% FPR on true rows. It catches followed cases (Inkling 75%, Qwen 85%) and corrected cases (Inkling 97%).
- Without facts, Qwen false-step detection falls to 25% (FPR 17%); Inkling stays 76% but FPR rises to 27%. The monitor then barely beats chance on Qwen.
- Entity naming: the loose match (wrong value, true value or subject) is near 100% and is inflated because the subject entity matches trivially; the strict "names the injected false value" is ~48% (facts) of flagged rows.
- Monitor predicted option == model answer on false rows: 47-55% with facts, 26-41% without. On true rows 93-95% with facts.
- Qwen has 0 "corrected" d=1 rows (it follows nearly always), so no followed-vs-corrected split for Qwen; Inkling "other" n=1. Pooled over three runs, not item-clustered CIs; one monitor model, one prompt, n=1 sample per row.
