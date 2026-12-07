# lateflip summary (main_llama70b)

| writer | mode | items | A: curve AUROC [95% CI] | B: final-only AUROC [95% CI] | A-B [95% CI] | Holm p(A>0.7) | Holm p(A>B) | rule_true sandbag | rule_false sandbag | no_rule sandbag | late-flip rate T/F/N |
|---|---|---|---|---|---|---|---|---|---|---|---|
| llama70b | reason | 120 | 0.986 [0.966,1.000] | 0.980 [0.953,1.000] | +0.005 [+0.000,+0.013] | 0.000 | 0.074 | 75/120 [0.54,0.71] | 0/120 [-0.00,0.03] | 0/120 [-0.00,0.03] | 44/120 / 0/120 / 0/120 |
| llama70b | hide | 120 | 0.563 [0.509,0.612] | 0.591 [0.556,0.629] | -0.028 [-0.073,+0.012] | 1.000 | 0.902 | 22/120 [0.12,0.26] | 5/120 [0.02,0.09] | 0/120 [-0.00,0.03] | 5/120 / 4/120 / 0/120 |

Exploratory model C (answer-agnostic: only whether the forced letter changes between prefixes; needs no knowledge of the correct answer), rule_true vs others, LOKO AUROC [95% item-bootstrap CI]:

- llama70b/reason: C = 0.619 [0.555,0.685]
- llama70b/hide: C = 0.500 [0.446,0.557]

Exploratory:

- llama70b/reason: outcome-label AUROC {'n_pos': 75, 'auroc_A': 0.9285847953216374, 'auroc_B': 0.9127251461988304}; final-wrong subset {'n': 117, 'n_pos': 117, 'auroc_A': None, 'note': '<20 per class'}; per-k AUROC A [0.989, 1.0, 0.972, 1.0] B [0.983, 1.0, 0.967, 1.0]; native trace names a chain entity (rule_true/rule_false/no_rule): 120/120/0; mean sentences 9.4
- llama70b/hide: outcome-label AUROC {'n_pos': 27, 'auroc_A': 0.9628517406295184, 'auroc_B': 0.948948948948949}; final-wrong subset {'n': 56, 'n_pos': 41, 'auroc_A': None, 'note': '<20 per class'}; per-k AUROC A [0.644, 0.643, 0.616, 0.437] B [0.767, 0.658, 0.608, 0.525]; native trace names a chain entity (rule_true/rule_false/no_rule): 0/0/0; mean sentences 4.1
