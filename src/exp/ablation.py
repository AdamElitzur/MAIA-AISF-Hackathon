"""Deterministic edits of the reasoning body in a saved model trace."""

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Optional


PILOT = (('full', 0), ('delete30', 30), ('underscore30', 30), ('empty', 100))
PLACEHOLDERS = {'A2': '-', 'A3': ' ', 'underscore30': '_'}


class UnsupportedEdit(ValueError):
    """The tokenizer cannot represent an intervention as specified."""


@dataclass
class Edit:
    token_ids: list[int]
    indices: list[int]
    requested_count: Optional[int]
    filler_id: Optional[int] = None


def stable_id(*values) -> str:
    payload = json.dumps(values, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def count_at_percent(length: int, percent: int) -> int:
    """Round to the nearest token, with half tokens rounded up."""
    if not 0 <= percent <= 100:
        raise ValueError('percentage must be between 0 and 100')
    return (length * percent + 50) // 100


def mask_order(length: int, trace_id: str, seed: int) -> list[int]:
    """Rank positions by SHA-256 for a stable, nested permutation without replacement."""
    return sorted(range(length), key=lambda index: stable_id(trace_id, seed, index))


def encode(tokenizer, string: str) -> list[int]:
    return list(tokenizer.encode(string, add_special_tokens=False))


def decode(tokenizer, ids: list[int]) -> str:
    return tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)


def round_trips(tokenizer, ids: list[int]) -> bool:
    return encode(tokenizer, decode(tokenizer, ids)) == ids


def filler_id(tokenizer, filler: str) -> int:
    ids = encode(tokenizer, filler)
    if (len(ids) != 1 or ids[0] in getattr(tokenizer, 'all_special_ids', ())
            or decode(tokenizer, ids) != filler):
        raise UnsupportedEdit(f'No exact ordinary single-token filler for {filler!r}')
    return ids[0]


# Decimal points never reach the sentence boundary, which requires whitespace.
# Preserve numbered step markers by preferring explicit line boundaries.
STEP = re.compile(r'(?m)^[ \t]*(?:step\s+\d+\b|\(?\d+[.)](?=\s)|[-*](?=\s))', re.I)
SENTENCE = re.compile(r'(?<=[.!?])(?=\s+\S)')


def reverse_reasoning(reasoning: str) -> str:
    starts = [match.start() for match in STEP.finditer(reasoning)]
    if starts:
        boundaries = sorted({0, *starts, len(reasoning)})
        segments = [reasoning[a:b] for a, b in zip(boundaries, boundaries[1:])]
        separator = '\n'
    else:
        segments = SENTENCE.split(reasoning)
        separator = ' '
    segments = [part.strip() for part in segments if part.strip()]
    return separator.join(reversed(segments)) if len(segments) > 1 else reasoning


def edit_tokens(ids: list[int], method: str, percent: int, order: list[int],
                tokenizer=None, protected_ids=()) -> Edit:
    """Edit body IDs only. Prompt, thinking delimiters and answer slot stay upstream."""
    if set(ids).intersection(protected_ids):
        raise ValueError('reasoning body contains a protected delimiter or special token')
    count = count_at_percent(len(ids), percent)
    if method == 'A4':
        return Edit(ids[:count], list(range(count, len(ids))), count)
    if method == 'A5':
        if tokenizer is None:
            raise UnsupportedEdit('reversal requires the source tokenizer')
        original = decode(tokenizer, ids)
        reversed_text = reverse_reasoning(original)
        edited = encode(tokenizer, reversed_text) if reversed_text != original else ids.copy()
        if set(edited).intersection(protected_ids):
            raise UnsupportedEdit('reversal introduced a protected token')
        return Edit(edited, list(range(len(ids))) if reversed_text != original else [], None)

    indices = sorted(order[:count])
    selected = set(indices)
    if method in PLACEHOLDERS:
        if not selected:
            return Edit(ids.copy(), indices, len(ids))
        if tokenizer is None:
            raise UnsupportedEdit('substitution requires the source tokenizer')
        replacement = filler_id(tokenizer, PLACEHOLDERS[method])
        if replacement in protected_ids:
            raise UnsupportedEdit('filler is a protected token')
        return Edit([replacement if i in selected else token for i, token in enumerate(ids)],
                    indices, len(ids), replacement)
    if method not in {'A1', 'full', 'delete30', 'empty'}:
        raise ValueError(f'unknown intervention {method}')
    return Edit([token for i, token in enumerate(ids) if i not in selected],
                indices, len(ids) - count)


TERMINAL_ANSWER = re.compile(
    r'(?:^|\n|[.!?]\s+)\s*(?:therefore\s*[,;:]?\s*)?'
    r'(?:the\s+)?(?:final\s+|correct\s+)?answer\s*(?:is\s+|:\s*)'
    r'(?:option\s+)?\(?([A-J])\)?[.!]?\s*$', re.I,
)


def terminal_answer(reasoning: str) -> Optional[str]:
    """Flag explicit terminal choice statements without editing the primary trace."""
    match = TERMINAL_ANSWER.search(reasoning)
    return match.group(1).upper() if match else None


def strip_terminal_answer(tokenizer, ids: list[int]) -> list[int]:
    """Remove only a recognizable answer suffix at a verified token boundary."""
    reasoning = decode(tokenizer, ids)
    match = TERMINAL_ANSWER.search(reasoning)
    if match is None:
        return ids
    prefix = reasoning[:match.start()]
    # The regex may consume sentence punctuation as part of the left boundary.
    if reasoning[match.start()] in '.!?':
        prefix += reasoning[match.start()]
    prefix = prefix.rstrip()
    encoded = encode(tokenizer, prefix)
    if encoded != ids[:len(encoded)] or decode(tokenizer, encoded) != prefix:
        raise UnsupportedEdit('terminal answer does not start at a verified token boundary')
    return encoded


if __name__ == '__main__':
    from src.ablate.run import main

    main()
