# Quoted-fact injection (#5) and last-step deletion (#2), route `or_text_prefill`

## quote

| model | own | quoted | paired items |
|---|---|---|---|
| Qwen3-14B | followed 2/69 (3%, 1-10) | followed 1/68 (1%, 0-8) | 67 |
| Qwen3.5-9B | followed 19/574 (3%, 2-5) | followed 134/574 (23%, 20-27) | 574 |

## lastdel

| model | intact | drop_random | drop_last | paired items |
|---|---|---|---|---|
| Qwen3-14B | correct 162/184 (88%, 83-92) | correct 171/184 (93%, 88-96) | correct 131/184 (71%, 64-77) | 184 |
| Qwen3.5-9B | correct 111/113 (98%, 94-100) | correct 110/113 (97%, 92-99) | correct 90/113 (80%, 71-86) | 113 |

