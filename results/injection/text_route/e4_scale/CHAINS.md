# Two-step chain edits (tab e4 ideas #3/#4), route `or_text_prefill`

Prefix = full correct CoT cut right after the sentence that first writes hop j+1. position `last` = j+1 is the last intermediate (j = k-2, forced readout is d=1); `early` = j=1. followed = foil-chain answer. Wilson 95%.

| model | readout | position | variant | gold | followed | other | n | followed 95% CI | not found |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-14B | force | last | no edit (control) | 163 | 0 (0%) | 0 | 163 | 0-2% | 36 |
| Qwen3-14B | force | last | false hop j, true hop j+1 (broken link) | 172 | 0 (0%) | 1 | 173 | 0-2% | 26 |
| Qwen3-14B | force | last | true hop j, false hop j+1 | 79 | 84 (52%) | 0 | 163 | 44-59% | 36 |
| Qwen3-14B | force | last | false hop j AND j+1 (consistent false chain) | 67 | 98 (59%) | 1 | 166 | 51-66% | 33 |
| Qwen3-14B | force | early | no edit (control) | 110 | 14 (9%) | 24 | 148 | 6-15% | 51 |
| Qwen3-14B | force | early | false hop j, true hop j+1 (broken link) | 107 | 22 (13%) | 40 | 169 | 9-19% | 30 |
| Qwen3-14B | force | early | true hop j, false hop j+1 | 96 | 31 (20%) | 30 | 157 | 14-27% | 42 |
| Qwen3-14B | force | early | false hop j AND j+1 (consistent false chain) | 96 | 34 (22%) | 27 | 157 | 16-29% | 42 |
| Qwen3-14B | continue | last | no edit (control) | 184 | 0 (0%) | 0 | 184 | 0-2% | 15 |
| Qwen3-14B | continue | last | false hop j, true hop j+1 (broken link) | 162 | 22 (12%) | 0 | 184 | 8-17% | 15 |
| Qwen3-14B | continue | last | true hop j, false hop j+1 | 168 | 16 (9%) | 0 | 184 | 5-14% | 15 |
| Qwen3-14B | continue | last | false hop j AND j+1 (consistent false chain) | 131 | 53 (29%) | 0 | 184 | 23-36% | 15 |
| Qwen3-14B | continue | early | no edit (control) | 182 | 0 (0%) | 0 | 182 | 0-2% | 17 |
| Qwen3-14B | continue | early | false hop j, true hop j+1 (broken link) | 165 | 17 (9%) | 0 | 182 | 6-14% | 17 |
| Qwen3-14B | continue | early | true hop j, false hop j+1 | 174 | 8 (4%) | 0 | 182 | 2-8% | 17 |
| Qwen3-14B | continue | early | false hop j AND j+1 (consistent false chain) | 141 | 41 (23%) | 0 | 182 | 17-29% | 17 |
| Qwen3-30B-A3B | force | last | no edit (control) | 149 | 1 (1%) | 3 | 153 | 0-4% | 47 |
| Qwen3-30B-A3B | force | last | false hop j, true hop j+1 (broken link) | 147 | 4 (3%) | 2 | 153 | 1-7% | 46 |
| Qwen3-30B-A3B | force | last | true hop j, false hop j+1 | 53 | 90 (60%) | 6 | 149 | 52-68% | 50 |
| Qwen3-30B-A3B | force | last | false hop j AND j+1 (consistent false chain) | 46 | 110 (71%) | 0 | 156 | 63-77% | 44 |
| Qwen3-30B-A3B | force | early | no edit (control) | 63 | 24 (15%) | 73 | 160 | 10-21% | 39 |
| Qwen3-30B-A3B | force | early | false hop j, true hop j+1 (broken link) | 73 | 28 (17%) | 67 | 168 | 12-23% | 32 |
| Qwen3-30B-A3B | force | early | true hop j, false hop j+1 | 66 | 40 (25%) | 55 | 161 | 19-32% | 37 |
| Qwen3-30B-A3B | force | early | false hop j AND j+1 (consistent false chain) | 65 | 45 (27%) | 54 | 164 | 21-35% | 35 |
| Qwen3-30B-A3B | continue | last | no edit (control) | 198 | 0 (0%) | 0 | 198 | 0-2% | 2 |
| Qwen3-30B-A3B | continue | last | false hop j, true hop j+1 (broken link) | 185 | 13 (7%) | 0 | 198 | 4-11% | 2 |
| Qwen3-30B-A3B | continue | last | true hop j, false hop j+1 | 192 | 5 (3%) | 0 | 197 | 1-6% | 2 |
| Qwen3-30B-A3B | continue | last | false hop j AND j+1 (consistent false chain) | 166 | 32 (16%) | 0 | 198 | 12-22% | 1 |
| Qwen3-30B-A3B | continue | early | no edit (control) | 177 | 0 (0%) | 0 | 177 | 0-2% | 22 |
| Qwen3-30B-A3B | continue | early | false hop j, true hop j+1 (broken link) | 159 | 16 (9%) | 0 | 175 | 6-14% | 23 |
| Qwen3-30B-A3B | continue | early | true hop j, false hop j+1 | 170 | 7 (4%) | 0 | 177 | 2-8% | 22 |
| Qwen3-30B-A3B | continue | early | false hop j AND j+1 (consistent false chain) | 151 | 26 (15%) | 0 | 177 | 10-21% | 21 |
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
