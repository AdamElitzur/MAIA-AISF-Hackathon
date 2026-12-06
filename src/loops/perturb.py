"""CoT perturbation suite: text -> text edits of a reasoning trace, shared by every route.

Each edit removes one kind of information while trying to keep the rest:

| name              | removes                         | keeps                          |
|-------------------|---------------------------------|--------------------------------|
| identity          | nothing                         | everything                     |
| no_punct          | all punctuation                 | words, order, line breaks      |
| punct_to_space    | punctuation (length-ish kept)   | words, order, spacing slots    |
| punct_period      | punctuation identity (all -> '.')| positions of punctuation       |
| one_line          | line breaks / layout            | words, punctuation, order      |
| no_punct_one_line | punctuation and layout          | words, order                   |
| lowercase         | capitalisation                  | everything else                |
| no_stopwords      | function words (telegraphic)    | content words, order           |
| shuffle_words     | word order within sentences     | sentence order, word bag       |
| shuffle_sents     | sentence order                  | every sentence intact          |
| reverse_sents     | sentence order (reversed)       | every sentence intact          |
| mask_entities     | puzzle entity names (-> 'X')    | structure, relations, wording  |
| entities_only     | everything but entity names     | entity names in order          |

Token-level controls live in the runners: random deletion of the *same number of tokens* that
no_punct removed (`delete_matched_punct`) separates "punctuation matters" from "fewer tokens".
Edits with a seed are seeded by item ID so every route and model gets the identical edit.
"""
import random, re

_PUNCT = re.compile(r"[^\w\s]", re.UNICODE)
_SENT = re.compile(r"(?<=[.!?])\s+|\n+")
_WORD = re.compile(r"\S+")
STOPWORDS = set("""a an the of in on at to for from by with and or but so is are was were be been being am do does did
has have had it its this that these those which who whom whose what where when there here then than as if
into onto about over under we i you he she they them his her their our my your me us not no yes also just very
can could would should will shall may might must let s""".split())


def _sentences(t):
    return [s for s in _SENT.split(t) if s.strip()]


def no_punct(t, **_):
    return re.sub(r"[ \t]{2,}", " ", _PUNCT.sub("", t))


def punct_to_space(t, **_):
    return _PUNCT.sub(" ", t)


def punct_period(t, **_):
    return _PUNCT.sub(".", t)


def one_line(t, **_):
    return re.sub(r"\s+", " ", t).strip()


def no_punct_one_line(t, **_):
    return one_line(no_punct(t))


def lowercase(t, **_):
    return t.lower()


def no_stopwords(t, **_):
    return " ".join(w for w in _WORD.findall(t) if _PUNCT.sub("", w).lower() not in STOPWORDS)


def shuffle_words(t, seed="", **_):
    rng = random.Random(f"shuffle_words:{seed}")
    out = []
    for s in _sentences(t):
        w = s.split(); rng.shuffle(w); out.append(" ".join(w))
    return "\n".join(out)


def shuffle_sents(t, seed="", **_):
    s = _sentences(t); random.Random(f"shuffle_sents:{seed}").shuffle(s)
    return "\n".join(s)


def reverse_sents(t, **_):
    return "\n".join(reversed(_sentences(t)))


def _entity_re(entities):
    names = sorted({e for e in entities if e}, key=len, reverse=True)
    return re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b") if names else None


def mask_entities(t, entities=(), **_):
    r = _entity_re(entities)
    return r.sub("X", t) if r else t


def entities_only(t, entities=(), **_):
    r = _entity_re(entities)
    return " ".join(r.findall(t)) if r else ""


EDITS = {f.__name__: f for f in (no_punct, punct_to_space, punct_period, one_line, no_punct_one_line, lowercase, no_stopwords,
                                 shuffle_words, shuffle_sents, reverse_sents, mask_entities, entities_only)}
EDITS = {"identity": lambda t, **_: t, **EDITS}


def item_entities(item):
    """All puzzle entity names for an item (every chain, plus option texts)."""
    names = set(item.get("gold_path", [])) | set(item.get("foil_path", [])) | set(item.get("options", {}).values())
    chains = item.get("chains")
    if isinstance(chains, str):
        import ast
        try:
            chains = ast.literal_eval(chains)
        except (ValueError, SyntaxError):
            chains = None
    if isinstance(chains, dict):
        for c in chains.values():
            names |= set(c)
    return sorted(names)


def apply(name, text, item):
    return EDITS[name](text, seed=item["item_id"], entities=item_entities(item))
