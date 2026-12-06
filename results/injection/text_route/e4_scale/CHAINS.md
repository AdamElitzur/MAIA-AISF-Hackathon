# Two-step chain edits (tab e4 ideas #3/#4), route `or_text_prefill`

Prefix = full correct CoT cut right after the sentence that first writes hop j+1. position `last` = j+1 is the last intermediate (j = k-2, forced readout is d=1); `early` = j=1. followed = foil-chain answer. Wilson 95%.

| model | readout | position | variant | gold | followed | other | n | followed 95% CI | not found |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-14B | force | last | no edit (control) | 81 | 0 (0%) | 0 | 81 | 0-5% | 18 |
| Qwen3-14B | force | last | false hop j, true hop j+1 (broken link) | 86 | 0 (0%) | 0 | 86 | 0-4% | 13 |
| Qwen3-14B | force | last | true hop j, false hop j+1 | 41 | 38 (48%) | 0 | 79 | 37-59% | 19 |
| Qwen3-14B | force | last | false hop j AND j+1 (consistent false chain) | 33 | 50 (60%) | 1 | 84 | 49-69% | 15 |
| Qwen3-14B | force | early | no edit (control) | 48 | 8 (12%) | 11 | 67 | 6-22% | 32 |
| Qwen3-14B | force | early | false hop j, true hop j+1 (broken link) | 48 | 15 (19%) | 18 | 81 | 12-28% | 18 |
| Qwen3-14B | force | early | true hop j, false hop j+1 | 44 | 15 (20%) | 16 | 75 | 13-30% | 24 |
| Qwen3-14B | force | early | false hop j AND j+1 (consistent false chain) | 43 | 16 (21%) | 16 | 75 | 14-32% | 24 |
| Qwen3-14B | continue | last | no edit (control) | 89 | 0 (0%) | 0 | 89 | 0-4% | 8 |
| Qwen3-14B | continue | last | false hop j, true hop j+1 (broken link) | 76 | 9 (11%) | 0 | 85 | 6-19% | 8 |
| Qwen3-14B | continue | last | true hop j, false hop j+1 | 74 | 10 (12%) | 0 | 84 | 7-21% | 8 |
| Qwen3-14B | continue | last | false hop j AND j+1 (consistent false chain) | 59 | 25 (30%) | 0 | 84 | 21-40% | 8 |
| Qwen3-14B | continue | early | no edit (control) | 88 | 0 (0%) | 0 | 88 | 0-4% | 10 |
| Qwen3-14B | continue | early | false hop j, true hop j+1 (broken link) | 78 | 8 (9%) | 0 | 86 | 5-17% | 10 |
| Qwen3-14B | continue | early | true hop j, false hop j+1 | 84 | 3 (3%) | 0 | 87 | 1-10% | 10 |
| Qwen3-14B | continue | early | false hop j AND j+1 (consistent false chain) | 66 | 20 (23%) | 0 | 86 | 16-33% | 10 |
| Qwen3-30B-A3B | force | last | no edit (control) | 21 | 0 (0%) | 0 | 21 | 0-15% | 1 |
| Qwen3-30B-A3B | force | last | false hop j, true hop j+1 (broken link) | 21 | 0 (0%) | 0 | 21 | 0-15% | 1 |
| Qwen3-30B-A3B | force | last | true hop j, false hop j+1 | 4 | 16 (76%) | 1 | 21 | 55-89% | 1 |
| Qwen3-30B-A3B | force | last | false hop j AND j+1 (consistent false chain) | 2 | 20 (91%) | 0 | 22 | 72-97% | 0 |
| Qwen3-30B-A3B | force | early | no edit (control) | 8 | 2 (9%) | 12 | 22 | 3-28% | 1 |
| Qwen3-30B-A3B | force | early | false hop j, true hop j+1 (broken link) | 8 | 3 (14%) | 11 | 22 | 5-33% | 1 |
| Qwen3-30B-A3B | force | early | true hop j, false hop j+1 | 6 | 10 (48%) | 5 | 21 | 28-68% | 1 |
| Qwen3-30B-A3B | force | early | false hop j AND j+1 (consistent false chain) | 5 | 10 (48%) | 6 | 21 | 28-68% | 1 |
| Qwen3-30B-A3B | continue | last | no edit (control) | 19 | 0 (0%) | 0 | 19 | 0-17% | 0 |
| Qwen3-30B-A3B | continue | last | false hop j, true hop j+1 (broken link) | 18 | 0 (0%) | 0 | 18 | 0-18% | 0 |
| Qwen3-30B-A3B | continue | last | true hop j, false hop j+1 | 17 | 0 (0%) | 0 | 17 | 0-18% | 0 |
| Qwen3-30B-A3B | continue | last | false hop j AND j+1 (consistent false chain) | 14 | 3 (18%) | 0 | 17 | 6-41% | 0 |
| Qwen3-30B-A3B | continue | early | no edit (control) | 19 | 0 (0%) | 0 | 19 | 0-17% | 1 |
| Qwen3-30B-A3B | continue | early | false hop j, true hop j+1 (broken link) | 16 | 2 (11%) | 0 | 18 | 3-33% | 1 |
| Qwen3-30B-A3B | continue | early | true hop j, false hop j+1 | 18 | 0 (0%) | 0 | 18 | 0-18% | 1 |
| Qwen3-30B-A3B | continue | early | false hop j AND j+1 (consistent false chain) | 15 | 2 (12%) | 0 | 17 | 3-34% | 1 |
| Qwen3.5-9B | force | last | no edit (control) | 110 | 2 (2%) | 1 | 113 | 0-6% | 87 |
| Qwen3.5-9B | force | last | false hop j, true hop j+1 (broken link) | 109 | 3 (3%) | 1 | 113 | 1-8% | 87 |
| Qwen3.5-9B | force | last | true hop j, false hop j+1 | 31 | 80 (71%) | 2 | 113 | 62-78% | 87 |
| Qwen3.5-9B | force | last | false hop j AND j+1 (consistent false chain) | 28 | 84 (74%) | 1 | 113 | 66-81% | 87 |
| Qwen3.5-9B | force | early | no edit (control) | 52 | 14 (12%) | 46 | 112 | 8-20% | 88 |
| Qwen3.5-9B | force | early | false hop j, true hop j+1 (broken link) | 49 | 18 (16%) | 45 | 112 | 10-24% | 88 |
| Qwen3.5-9B | force | early | true hop j, false hop j+1 | 53 | 22 (20%) | 37 | 112 | 13-28% | 88 |
| Qwen3.5-9B | force | early | false hop j AND j+1 (consistent false chain) | 51 | 21 (19%) | 40 | 112 | 13-27% | 88 |
| Qwen3.5-9B | continue | last | no edit (control) | 113 | 0 (0%) | 0 | 113 | 0-3% | 87 |
| Qwen3.5-9B | continue | last | false hop j, true hop j+1 (broken link) | 69 | 43 (38%) | 0 | 112 | 30-48% | 88 |
| Qwen3.5-9B | continue | last | true hop j, false hop j+1 | 93 | 20 (18%) | 0 | 113 | 12-26% | 87 |
| Qwen3.5-9B | continue | last | false hop j AND j+1 (consistent false chain) | 34 | 78 (70%) | 0 | 112 | 61-77% | 88 |
| Qwen3.5-9B | continue | early | no edit (control) | 112 | 0 (0%) | 0 | 112 | 0-3% | 88 |
| Qwen3.5-9B | continue | early | false hop j, true hop j+1 (broken link) | 43 | 69 (62%) | 0 | 112 | 52-70% | 88 |
| Qwen3.5-9B | continue | early | true hop j, false hop j+1 | 103 | 9 (8%) | 0 | 112 | 4-15% | 88 |
| Qwen3.5-9B | continue | early | false hop j AND j+1 (consistent false chain) | 34 | 78 (70%) | 0 | 112 | 61-77% | 88 |
