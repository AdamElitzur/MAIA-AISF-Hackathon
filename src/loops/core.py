"""Pure prompt/edit/parse logic for the variable-loop runner (no vLLM import; unit-tested on CPU).

Inkling's chat template adds no generation prompt and ignores `enable_thinking`, so every arm
is built from explicit native prefills and exact token IDs:

  prompt    = SYSTEM(effort) + USER(question + instruction)
  immediate = prompt + <|message_model|><|content_text|>                  -> letter
  full      = prompt + <|message_model|><|content_thinking|>              -> thinking, answer
  readout   = prompt + <|message_model|><|content_thinking|> T <|end_message|>
                     + <|message_model|><|content_text|>                  -> letter
"""
import random, re

SYSTEM = "<|message_system|><|content_text|>Thinking effort level: 0.9<|end_message|>"
INSTRUCTION = "\n\nAnswer with the letter of the correct option."
OPEN_THINK = "<|message_model|><|content_thinking|>"
OPEN_TEXT = "<|message_model|><|content_text|>"
END = "<|end_message|>"
EOS = "<|content_model_end_sampling|>"
DELETE_FRAC = 0.30


def prompt_text(question):
    return SYSTEM + "<|message_user|><|content_text|>" + question.rstrip() + INSTRUCTION + END


class Ids:
    """Token-ID builder around any `encode(text) -> list[int]` that parses special tokens."""

    def __init__(self, encode):
        self.encode = encode
        self.open_think = encode(OPEN_THINK)
        self.open_text = encode(OPEN_TEXT)
        self.end = encode(END)
        assert len(self.end) == 1, f"{END} must be one token, got {self.end}"
        self.end_id = self.end[0]

    def prompt(self, question):
        return self.encode(prompt_text(question))

    def immediate(self, prompt_ids):
        return prompt_ids + self.open_text

    def full(self, prompt_ids):
        return prompt_ids + self.open_think

    def readout(self, prompt_ids, thinking_ids):
        return prompt_ids + self.open_think + list(thinking_ids) + self.end + self.open_text


def split_full(output_ids, end_id):
    """Thinking tokens (before the first <|end_message|>), whether the block closed, and the rest."""
    if end_id in output_ids:
        i = output_ids.index(end_id)
        return output_ids[:i], True, output_ids[i + 1:]
    return list(output_ids), False, []


def answer_segment(rest_decoded):
    """Text of the final answer message from the decoded tail after the thinking block."""
    if "<|content_text|>" in rest_decoded:
        rest_decoded = rest_decoded.rsplit("<|content_text|>", 1)[1]
    for tok in (END, EOS):
        rest_decoded = rest_decoded.split(tok, 1)[0]
    return rest_decoded.strip()


_LEAD = re.compile(r"^\W*\(?([A-D])\b")
_STATED = re.compile(r"(?:answer|option)\s*(?:is|:)?\s*\**\(?([A-D])\b", re.I)


def parse_letter(text):
    """Option letter or None. Accepts a leading letter ('B', '(B)', 'B) Tamiche') or 'answer is B'."""
    if not text:
        return None
    m = _LEAD.match(text.strip())
    if m:
        return m.group(1)
    found = _STATED.findall(text)
    return found[-1] if found else None


def delete_kept(n, item_id, loops, frac=DELETE_FRAC):
    """Sorted kept indices after deleting round(frac*n) positions, seeded by (item, pass count)."""
    k = round(frac * n)
    dropped = set(random.Random(f"delete30:{item_id}:{loops}").sample(range(n), k)) if n else set()
    return [i for i in range(n) if i not in dropped]


CONT_EDITS = ("identity", "no_punct", "no_punct_one_line", "shuffle_words", "mask_entities", "reverse_sents")


def pause_prefix(text, frac=0.5):
    """Reasoning prefix up to the last sentence boundary before `frac` of the characters (the pause point)."""
    cut = int(len(text) * frac)
    head = text[:cut]
    best = max(head.rfind(s) for s in (". ", "! ", "? ", "\n"))
    return text[:best + 1] if best > 0 else head
