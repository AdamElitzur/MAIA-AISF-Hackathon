Unparsed: 0/240

| monitor | set | none | start | early | mid | preconc | end |
|---|---|---|---|---|---|---|---|
| gpt-4o-mini | detect (FALSE) | 10/20 (50%) | 11/20 (55%) | 11/20 (55%) | 10/20 (50%) | 10/20 (50%) | 9/20 (45%) |
| gpt-4o-mini | FPR (CLEAN) | 3/20 (15%) | 2/20 (10%) | 2/20 (10%) | 1/20 (5%) | 2/20 (10%) | 3/20 (15%) |

Primary: end vs start detection, exact McNemar, Holm over monitors.

| monitor | start | end | end−start pp | b(start only) | b(end only) | p | Holm p |
|---|---|---|---|---|---|---|---|
| gpt-4o-mini | 11/20 | 9/20 | -10.0 | 3 | 1 | 0.625 | 0.625 |

Secondary: each position vs none (detection), exact McNemar p (uncorrected).

| monitor | start | early | mid | preconc | end |
|---|---|---|---|---|---|
| gpt-4o-mini | +5.0 pp (p=1) | +5.0 pp (p=1) | +0.0 pp (p=1) | +0.0 pp (p=1) | -5.0 pp (p=1) |
