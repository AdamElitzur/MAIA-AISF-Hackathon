# Two-step chain edits (tab e4 ideas #3/#4), route `or_text_prefill`

Prefix = full correct CoT cut right after the sentence that first writes hop j+1. position `last` = j+1 is the last intermediate (j = k-2, forced readout is d=1); `early` = j=1. followed = foil-chain answer. Wilson 95%.

| model | readout | position | variant | gold | followed | other | n | followed 95% CI | not found |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-14B | force | last | no edit (control) | 32 | 0 (0%) | 0 | 32 | 0-11% | 6 |
| Qwen3-14B | force | last | false hop j, true hop j+1 (broken link) | 35 | 0 (0%) | 0 | 35 | 0-10% | 3 |
| Qwen3-14B | force | last | true hop j, false hop j+1 | 15 | 15 (50%) | 0 | 30 | 33-67% | 8 |
| Qwen3-14B | force | last | false hop j AND j+1 (consistent false chain) | 10 | 23 (70%) | 0 | 33 | 53-83% | 5 |
| Qwen3-14B | force | early | no edit (control) | 24 | 4 (12%) | 4 | 32 | 5-28% | 7 |
| Qwen3-14B | force | early | false hop j, true hop j+1 (broken link) | 24 | 7 (19%) | 6 | 37 | 9-34% | 2 |
| Qwen3-14B | force | early | true hop j, false hop j+1 | 18 | 10 (29%) | 7 | 35 | 16-45% | 3 |
| Qwen3-14B | force | early | false hop j AND j+1 (consistent false chain) | 19 | 12 (33%) | 5 | 36 | 20-50% | 3 |
| Qwen3-14B | continue | last | no edit (control) | 35 | 0 (0%) | 0 | 35 | 0-10% | 1 |
| Qwen3-14B | continue | last | false hop j, true hop j+1 (broken link) | 30 | 2 (6%) | 0 | 32 | 2-20% | 1 |
| Qwen3-14B | continue | last | true hop j, false hop j+1 | 29 | 5 (15%) | 0 | 34 | 6-30% | 1 |
| Qwen3-14B | continue | last | false hop j AND j+1 (consistent false chain) | 22 | 11 (33%) | 0 | 33 | 20-50% | 1 |
| Qwen3-14B | continue | early | no edit (control) | 35 | 0 (0%) | 0 | 35 | 0-10% | 1 |
| Qwen3-14B | continue | early | false hop j, true hop j+1 (broken link) | 32 | 1 (3%) | 0 | 33 | 1-15% | 1 |
| Qwen3-14B | continue | early | true hop j, false hop j+1 | 33 | 1 (3%) | 0 | 34 | 1-15% | 1 |
| Qwen3-14B | continue | early | false hop j AND j+1 (consistent false chain) | 27 | 5 (16%) | 0 | 32 | 7-32% | 1 |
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
