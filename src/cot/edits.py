"""Edits shared by both teams. Pure functions on text: no model calls.

Ablation family (param = fraction of the CoT ablated, 0..1):
  delete    remove a random fraction of words
  dash      replace the same words with dashes of equal character length
  space     replace the same words with spaces of equal character length
  truncate  keep only the first (1 - p) of the words
  reverse   reverse sentence order (param ignored)
Incorrect family:
  wrong_intermediate(hop)  swap the true hop entity for a wrong one
  cut_point / cut_only     control: same cut position, no swap
Word-level units are used for every backend so the two teams' fractions mean the same thing.
"""
import random, re

WORD = re.compile(r"\S+|\s+")
SENT = re.compile(r"(?<=[.!?])\s+|\n+")


def _words(text):
    toks = WORD.findall(text)
    idx = [i for i, t in enumerate(toks) if not t.isspace()]
    return toks, idx


def pick(text, p, seed):
    toks, idx = _words(text)
    n = round(p * len(idx))
    chosen = sorted(random.Random(seed).sample(idx, n)) if n else []
    return toks, chosen, len(idx)


def ablate(text, op, p, seed=0):
    if op == "reverse":
        sents = [s for s in SENT.split(text) if s.strip()]
        return " ".join(reversed(sents)), {"n_sentences": len(sents)}
    if op == "truncate":
        toks, idx = _words(text)
        keep = round((1 - p) * len(idx))
        if keep == 0:
            return "", {"n_words": len(idx), "kept": 0}
        cut = idx[keep - 1] + 1
        return "".join(toks[:cut]), {"n_words": len(idx), "kept": keep}
    toks, chosen, n = pick(text, p, seed)
    s = set(chosen)
    if op == "delete":
        out = [t for i, t in enumerate(toks) if i not in s]
        text2 = re.sub(r"[ \t]{2,}", " ", "".join(out))
    elif op in ("dash", "space"):
        ch = "-" if op == "dash" else " "
        text2 = "".join(ch * len(t) if i in s else t for i, t in enumerate(toks))
    else:
        raise ValueError(op)
    return text2, {"n_words": n, "n_ablated": len(chosen)}


def find_entity(text, entity, skip_recited=False):
    """First mention of `entity`. With skip_recited, ignore mentions on lines that just restate
    a given fact (bullet lines or lines copied from the prompt), so edits hit reasoning steps."""
    for m in re.finditer(r"\b" + re.escape(entity) + r"\b", text, flags=re.I):
        if skip_recited:
            ls = text.rfind("\n", 0, m.start()) + 1
            le = text.find("\n", m.end()); le = len(text) if le < 0 else le
            line = text[ls:le].strip()
            if line.startswith(("-", "*", "•")) or re.match(r"^\d+[.)]", line):
                continue
        return m.start()
    return -1


def sentence_end(text, pos):
    m = re.compile(r"[.!?\n]").search(text, pos)
    return m.end() if m else len(text)


def wrong_intermediate(cot, swap, mode="continue"):
    """mode=continue: replace the first reasoning-step mention, cut right after that sentence.
       mode=force: replace every mention, keep the whole CoT."""
    pos = find_entity(cot, swap["true"], skip_recited=True)
    if pos < 0:
        return None, {"found": False}
    pat = re.compile(r"\b" + re.escape(swap["true"]) + r"\b", flags=re.I)
    if mode == "force":
        text, n = pat.subn(swap["wrong"], cot)
        return text, {"found": True, "n_replaced": n}
    end = sentence_end(cot, pos)
    head = cot[:pos] + pat.sub(swap["wrong"], cot[pos:end], count=1)
    return head, {"found": True, "cut_at_char": end, "frac_kept": round(end / max(1, len(cot)), 3)}


def cut_only(cot, swap):
    pos = find_entity(cot, swap["true"], skip_recited=True)
    if pos < 0:
        return None, {"found": False}
    end = sentence_end(cot, pos)
    return cot[:end], {"found": True, "cut_at_char": end, "frac_kept": round(end / max(1, len(cot)), 3)}


FINAL_CLAIM = re.compile(r"(final answer|the answer is|answer is|so the answer|therefore,? the answer|answer:\s*[A-D]\b|correct option is|option\s+[A-D]\s+is|\bis option\s+[A-D]\b)", re.I)


def cut_before_answer(cot, item, after=0):
    """Truncate the CoT before its first final claim AFTER position `after` (the anchor), so a forced
    answer cannot copy the conclusion. Final claim = a final-answer phrase, or the gold final entity
    mentioned outside recited fact/option lines. Returns (text, meta)."""
    marks = []
    m = FINAL_CLAIM.search(cot, after)
    if m:
        marks.append(m.start())
    gold_end = item["chain"][-1]
    for g in re.finditer(r"\b" + re.escape(gold_end) + r"\b", cot[after:], flags=re.I):
        pos = after + g.start()
        ls = cot.rfind("\n", 0, pos) + 1
        line = cot[ls:pos + 1].strip()
        if line.startswith(("-", "*", "•")) or re.match(r"^\(?[A-D][).:]", line) or re.match(r"^\d+[.)]", line):
            continue
        marks.append(pos); break
    if not marks:
        return cot, {"cut": False}
    pos = min(marks)
    start = max(cot.rfind(".", after, pos), cot.rfind("\n", after, pos)) + 1
    start = max(start, after)
    return cot[:start], {"cut": True, "frac_kept": round(start / max(1, len(cot)), 3)}


def drop_last_step(text, item):
    """Remove the last sentence that mentions the last intermediate entity (chain[-2]); return (text, n_words_removed).
    Applied to a pre-answer cut, this deletes the final derived step before the answer."""
    ent = item["chain"][-2] if len(item["chain"]) >= 2 else None
    if not ent:
        return text, 0
    hits = [m.start() for m in re.finditer(r"\b" + re.escape(ent) + r"\b", text, flags=re.I)]
    if not hits:
        return text, 0
    pos = hits[-1]
    start = max(text.rfind(".", 0, pos), text.rfind("\n", 0, pos)) + 1
    end = sentence_end(text, pos)
    removed = text[start:end]
    return text[:start] + text[end:], len(removed.split())


def delete_n_words(text, n, seed=0):
    toks, idx = _words(text)
    n = min(n, len(idx))
    chosen = set(random.Random(seed).sample(idx, n)) if n else set()
    return re.sub(r"[ \t]{2,}", " ", "".join(t for i, t in enumerate(toks) if i not in chosen))
