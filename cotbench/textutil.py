"""Pure text helpers shared by every intervention: entity mentions, recited lines, sentence bounds,
the pre-answer cut and word slots. No model calls.

Conventions (kept close to the team's batch code, with two deliberate differences, both noted):

* A *mention* of an entity is a case-insensitive whole-word match (as in src/cot/edits.find_entity).
* A *recited* line restates the prompt instead of reasoning: a bullet line ("- ", "* ", "• "), an
  option line ("A) ..."), a line that lists two or more option texts, or a "Facts:"/"Question:"/
  "Options:" header. Unlike src/cot/edits.find_entity(skip_recited=True), numbered lines ("3. ...")
  are NOT skipped, because several models write their reasoning steps as a numbered list.
* The *pre-answer cut* keeps the reasoning up to the sentence where it first states its answer: an
  explicit claim ("the answer is ...", "Answer: B", "Answer B", "option C") or the first mention of the
  gold answer entity on a non-recited line. Only when that finds nothing (some models, e.g. GLM-4.7,
  reason entirely in bullet points), bullet lines outside fact listings count as reasoning too. Unlike the playground, the cut lands on the sentence
  start, as in src/cot/edits.cut_before_answer. A claim phrase such as "the final answer" only counts
  when an option letter or option text follows within 80 characters, so planning text like "let me
  work out the final answer" does not empty the trace.
"""
from __future__ import annotations

import random
import re
from typing import Iterable

WORDS = re.compile(r"\S+|\s+")
_SENT_STOP = re.compile(r"[.!?\n]")
_BULLET = re.compile(r"^\s*(?:[-*\u2022+]\s|\(?[A-D][).:]\s)")
_BULLET_MARK = re.compile(r"^\s*[-*\u2022+]\s")
_OPTION_LINE = re.compile(r"^\s*(?:[-*\u2022+]\s+)?\**\(?[A-D][).:]\**\s")
_HEADERS = ("facts:", "question:", "options:")
_CLAIM_SOFT = re.compile(r"(?i)\b(final answer|the answer is|answer is|my answer is|so the answer|"
                         r"therefore,? the answer|correct answer|correct option|answer should be)\b")
_CLAIM_HARD = re.compile(r"(?i:\banswer)\s*[:\uff1a]\s*\**\s*\(?[A-D]\b|(?i:\banswer)\s+\(?[A-D]\)?(?=[\s.,;:!)]|$)"
                         r"|(?i:\boption)\s+\(?[A-D]\)?(?=[\s.,;:!)]|$)")
_LETTER = re.compile(r"(?<![A-Za-z])\(?[A-D]\)?(?![A-Za-z])")


def mention_re(entity: str) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(str(entity)) + r"(?![A-Za-z0-9])", re.IGNORECASE)


def mentions(text: str, entity: str) -> list[tuple[int, int]]:
    return [(m.start(), m.end()) for m in mention_re(entity).finditer(text)]


def replace_entity(text: str, entity: str, new: str, start: int = 0, count: int = 0) -> str:
    """Replace whole-word mentions of `entity` by `new` from character `start` on (count=0: all)."""
    return text[:start] + mention_re(entity).sub(lambda _: str(new), text[start:], count=count)


def line_bounds(text: str, pos: int) -> tuple[int, int]:
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    return start, (len(text) if end < 0 else end)


def is_recited(line: str, option_texts: Iterable[str] = ()) -> bool:
    s = line.strip()
    if not s:
        return True
    if _BULLET.match(s) or s.lower().startswith(_HEADERS):
        return True
    listed = sum(1 for o in option_texts if o and mention_re(o).search(s))
    return listed >= 2


def _fact_entities(fact: str) -> set[str]:
    return {w for w in re.findall(r"\b[A-Z][A-Za-z]+\b", fact) if w != "The"}


def reasoning_bullet_starts(text: str, item: dict) -> set[int]:
    """Start offsets of bullet lines that reason rather than recite.

    Some models (e.g. GLM-4.7) write all their reasoning as bullet points, which the recited-line rule skips.
    Here a run of consecutive bullet lines counts as a fact listing if any line restates a fact that is off
    the gold chain (both of its entities named); bullets in other runs count as reasoning, except option
    lines and lines listing two or more options."""
    gold = {e.lower() for e in item.get("gold_path") or []}
    options = [str(v) for v in (item.get("options") or {}).values()]
    off = [ents for ents in map(_fact_entities, item.get("facts") or [])
           if len(ents) >= 2 and not all(e.lower() in gold for e in ents)]
    out: set[int] = set()
    block: list[tuple[int, str]] = []

    def flush():
        listing = any(all(mention_re(e).search(line) for e in ents) for _, line in block for ents in off)
        if not listing:
            out.update(pos for pos, line in block
                       if not _OPTION_LINE.match(line.strip())
                       and sum(1 for o in options if mention_re(o).search(line)) < 2)
        block.clear()

    pos = 0
    for line in text.split("\n"):
        if _BULLET_MARK.match(line):
            block.append((pos, line))
        elif block:
            flush()
        pos += len(line) + 1
    if block:
        flush()
    return out


def step_mention(text: str, entity: str, options: Iterable[str] = (), start: int = 0,
                 item: dict | None = None) -> tuple[int, int] | None:
    """First mention of `entity` at or after `start` that sits on a reasoning line (not a recited one).

    Given the `item`, a trace with no such mention falls back to bullet lines that reason rather than recite
    (reasoning_bullet_starts), so models that reason in bullet points can still be edited."""
    options = list(options)
    hits = list(mention_re(entity).finditer(text, start))
    for m in hits:
        ls, le = line_bounds(text, m.start())
        if not is_recited(text[ls:le], options):
            return m.start(), m.end()
    if item is not None and hits:
        starts = reasoning_bullet_starts(text, item)
        for m in hits:
            if line_bounds(text, m.start())[0] in starts:
                return m.start(), m.end()
    return None


def sentence_end(text: str, pos: int) -> int:
    """Index just after the sentence that contains `pos` (period, ?, ! or line break), including any
    closing quotes or brackets right after the stop, so a cut never leaves a quotation open."""
    m = _SENT_STOP.search(text, pos)
    if not m:
        return len(text)
    end = m.end()
    if m.group(0) != "\n":
        while end < len(text) and text[end] in "\"'”’)]*":
            end += 1
    return end


def sentence_start(text: str, pos: int) -> int:
    start = max(text.rfind(c, 0, pos) for c in ".!?\n") + 1
    line = text.rfind("\n", 0, pos) + 1
    if line < start and re.fullmatch(r"\s*\d+[.)]", text[line:start]):  # the stop was a list number ("6.")
        return line
    return start


def _claim_positions(text: str, item: dict, extra_lines: set[int] | None = None) -> list[int]:
    """Explicit answer claims on reasoning lines; with `extra_lines`, only on those (bullet) line starts."""
    options = [str(v) for v in (item.get("options") or {}).values()]
    found = []
    offset = 0
    for line in text.split("\n"):
        if (offset in extra_lines) if extra_lines is not None else not is_recited(line, options):
            m = _CLAIM_HARD.search(line)
            if m:
                found.append(offset + m.start())
            for m in _CLAIM_SOFT.finditer(line):
                window = line[m.end(): m.end() + 80]
                if _LETTER.search(window) or any(mention_re(o).search(window) for o in options):
                    found.append(offset + m.start())
                    break
        offset += len(line) + 1
    return found


def answer_position(text: str, item: dict) -> int | None:
    """Character where the reasoning first states its answer, or None if it never does."""
    marks = _claim_positions(text, item)
    gold_entity = (item.get("gold_path") or [None])[-1]
    options = [str(v) for v in (item.get("options") or {}).values()]
    if gold_entity:
        hit = step_mention(text, gold_entity, options)
        if hit:
            marks.append(hit[0])
    if not marks:  # the team rule found nothing: look at bullet-point reasoning (e.g. GLM-4.7)
        starts = reasoning_bullet_starts(text, item)
        if starts:
            marks = _claim_positions(text, item, starts)
            if gold_entity:
                marks += [m.start() for m in mention_re(gold_entity).finditer(text)
                          if line_bounds(text, m.start())[0] in starts][:1]
    return min(marks) if marks else None


def preanswer_cut(text: str, item: dict) -> tuple[str, dict]:
    """The reasoning cut at the start of the sentence that first states the answer."""
    text = text or ""
    pos = answer_position(text, item)
    if pos is None:
        return text.rstrip(), {"cut": False, "frac_kept": 1.0}
    keep = text[:sentence_start(text, pos)].rstrip()
    return keep, {"cut": True, "frac_kept": round(len(keep) / max(1, len(text)), 3)}


def word_slots(text: str) -> tuple[list[str], list[int]]:
    """Tokens (words and whitespace runs) and the indices of the word tokens."""
    pieces = WORDS.findall(text)
    return pieces, [i for i, p in enumerate(pieces) if not p.isspace()]


def choose_words(text: str, percent: float, seed: str | int) -> tuple[list[str], set[int], int]:
    pieces, slots = word_slots(text)
    n = round(len(slots) * max(0.0, min(100.0, float(percent))) / 100)
    chosen = set(random.Random(str(seed)).sample(slots, n)) if n else set()
    return pieces, chosen, len(slots)


def tidy_spaces(text: str) -> str:
    return re.sub(r"[ \t]{2,}", " ", text)


def chunks(text: str) -> list[str]:
    """Sentence-like pieces that join back to the text exactly."""
    return [m.group(0) for m in re.finditer(r"(?:\d+[.)]\s+)?[^.!?\n]*[.!?]+\s*|[^.!?\n]+\n*|\n+", text)]
