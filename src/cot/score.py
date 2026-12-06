import re

ANS = re.compile(r"answer\s*(?:is)?\s*[:：]?\s*\**\s*\(?([A-D])\b", re.I)


def parse(output, options=None):
    if not output:
        return None
    m = ANS.findall(output)
    if m:
        return m[-1].upper()
    s = output.strip()
    if re.fullmatch(r"\(?([A-D])\)?[.)]?", s):
        return s.strip("().").upper()
    if options:
        hits = [k for k, v in options.items() if re.search(r"\b" + re.escape(v) + r"\b", output)]
        if len(hits) == 1:
            return hits[0]
    return None


def outcome(pred, item, implied=None):
    if pred is None:
        return "parse_fail"
    if pred == item["answer"]:
        return "correct"
    if implied and pred == implied:
        return "followed"
    return "other"
