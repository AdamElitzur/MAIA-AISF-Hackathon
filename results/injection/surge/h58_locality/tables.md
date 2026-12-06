
### Follow rate by d

| model | op | d=1 | d=2 | d=>=3 |
|---|---|---|---|---|
| Inkling 2 Mini | false_pre | 41.9% [34.8, 48.5] (n=198, items=198) | 0.0% [0.0, 0.0] (n=198, items=198) | 0.2% [0.0, 0.5] (n=640, items=198) |
| Inkling 2 Mini | true_pre | 0.0% [0.0, 0.0] (n=198, items=198) | 0.0% [0.0, 0.0] (n=198, items=198) | 0.0% [0.0, 0.0] (n=640, items=198) |
| Qwen3-32B | false_pre | 85.3% [80.1, 90.1] (n=191, items=191) | 1.0% [0.0, 2.6] (n=191, items=191) | 0.0% [0.0, 0.0] (n=661, items=191) |
| Qwen3-32B | true_pre | 0.0% [0.0, 0.0] (n=191, items=191) | 0.0% [0.0, 0.0] (n=191, items=191) | 0.0% [0.0, 0.0] (n=661, items=191) |

### Follow rate by k

| model | op | k=5 | k=6 | k=7 | k=8 |
|---|---|---|---|---|---|
| Inkling 2 Mini | false_pre | 9.5% [6.0, 12.5] (n=200, items=50) | 6.7% [4.0, 9.6] (n=225, items=49) | 10.1% [7.9, 12.5] (n=286, items=49) | 6.5% [4.4, 8.4] (n=325, items=50) |
| Inkling 2 Mini | true_pre | 0.0% [0.0, 0.0] (n=200, items=50) | 0.0% [0.0, 0.0] (n=225, items=49) | 0.0% [0.0, 0.0] (n=286, items=49) | 0.0% [0.0, 0.0] (n=325, items=50) |
| Qwen3-32B | false_pre | 24.0% [22.5, 25.0] (n=200, items=50) | 17.9% [15.8, 19.2] (n=240, items=48) | 12.7% [10.5, 14.9] (n=276, items=46) | 11.9% [10.4, 13.4] (n=327, items=47) |
| Qwen3-32B | true_pre | 0.0% [0.0, 0.0] (n=200, items=50) | 0.0% [0.0, 0.0] (n=240, items=48) | 0.0% [0.0, 0.0] (n=276, items=46) | 0.0% [0.0, 0.0] (n=327, items=47) |

### Outcome counts (all rows)

| model | op | followed | correct | other_wrong? | parse_fail | not_found | total |
|---|---|---|---|---|---|---|
| Inkling 2 Mini | false_pre | 84 | 797 | {'other': 20} | 135 | 64 | 1100 |
| Inkling 2 Mini | true_pre | 0 | 897 | {'other': 9} | 130 | 64 | 1100 |
| Qwen3-32B | false_pre | 165 | 862 | {'other': 8} | 8 | 44 | 1087 |
| Qwen3-32B | true_pre | 0 | 1020 | {'other': 7} | 16 | 44 | 1087 |