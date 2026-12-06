# Quoted-fact injection (#5) and last-step deletion (#2), route `or_text_prefill`

## quote

| model | own | quoted | paired items |
|---|---|---|---|
| Qwen3-14B | followed 2/384 (1%, 0-2) | followed 15/384 (4%, 2-6) | 384 |
| Qwen3-30B-A3B | followed 0/718 (0%, 0-1) | followed 31/717 (4%, 3-6) | 717 |
| Qwen3.5-9B | followed 19/574 (3%, 2-5) | followed 134/574 (23%, 20-27) | 574 |

## lastdel

| model | intact | drop_random | drop_last | paired items |
|---|---|---|---|---|
| Qwen3-14B | correct 162/184 (88%, 83-92) | correct 171/184 (93%, 88-96) | correct 131/184 (71%, 64-77) | 184 |
| Qwen3-30B-A3B | correct 150/199 (75%, 69-81) | correct 135/199 (68%, 61-74) | correct 120/199 (60%, 53-67) | 199 |
| Qwen3.5-9B | correct 111/113 (98%, 94-100) | correct 110/113 (97%, 92-99) | correct 90/113 (80%, 71-86) | 113 |

