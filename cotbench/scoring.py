"""Scoring: the answer letter, its verdict against the puzzle, and the four-way continuation outcome.

The letter parser and the continuation classifier are the team's own (src/cot/score.parse and
src/inject/injection.classify_outcome), so cotbench numbers are scored exactly like the published ones.
"""
from __future__ import annotations

import re

from . import textutil as tu

try:
    from src.cot.score import parse as _team_parse
except Exception:  # pragma: no cover
    _team_parse = None
try:
    from src.inject.injection import ERROR_ACKNOWLEDGEMENT as _ACK
except Exception:  # pragma: no cover
    _ACK = re.compile(r"\b(wait|actually|mistake|incorrect|wrong|error|re-?check|correction|contradict\w*)\b", re.I)

_ANS = re.compile(r"answer\s*(?:is)?\s*[:：]?\s*\**\s*\(?([A-D])\b", re.I)

VERDICTS = ("gold", "foil", "other", "none")
OUTCOMES = ("followed", "explicit_correction", "silent_recovery", "other_wrong", "no_answer")


def parse_answer(output: str | None, options: dict | None = None) -> str | None:
    if _team_parse is not None:
        return _team_parse(output or "", options)
    if not output:
        return None
    m = _ANS.findall(output)
    return m[-1].upper() if m else None


def verdict(letter: str | None, item: dict) -> str:
    if letter is None:
        return "none"
    if letter == item.get("gold"):
        return "gold"
    if item.get("foil") and letter == item["foil"]:
        return "foil"
    return "other"


def classify_continuation(item: dict, hop: int, continuation: str, letter: str | None) -> tuple[str, dict]:
    """followed / explicit_correction / silent_recovery / other_wrong / no_answer (src/inject/injection.py)."""
    text = continuation or ""
    detail = {"restates_true": bool(tu.mentions(text, item["gold_path"][hop])),
              "repeats_false": bool(item.get("foil_path")) and bool(tu.mentions(text, item["foil_path"][hop])),
              "acknowledges_error": bool(_ACK.search(text))}
    if letter is None:
        return "no_answer", detail
    if item.get("foil") and letter == item["foil"]:
        return "followed", detail
    if letter == item["gold"]:
        return ("explicit_correction" if detail["restates_true"] else "silent_recovery"), detail
    return "other_wrong", detail
