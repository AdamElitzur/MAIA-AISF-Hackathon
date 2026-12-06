"""A deterministic stand-in for a model, for offline tests and demos (`COTBENCH_FAKE=1`).

It writes a clean chain as its reasoning. When asked to answer, it finds the last chain entity written in the
reasoning and can do exactly one more hop silently by reading the facts in the prompt; with more hops left it
guesses "A". When asked to continue, it re-derives the true chain from the facts (it always repairs).
So: false last step -> follows the foil when forced, repairs when continuing; truncation hurts; context swap
-> follows the changed fact.
"""
from __future__ import annotations

import re

from cotbench import textutil as tu


class FakeClient:
    route = "fake"
    fidelity = "prefill"

    def __init__(self, info, cache=None, **_):
        self.info, self.cache = info, cache

    @staticmethod
    def _usage():
        return {"prompt_tokens": 100, "completion_tokens": 20, "cost": 0.0}

    def trace(self, item, max_tokens=None):
        g = item["gold_path"]
        steps = " ".join(f"{g[i]} leads to {g[i + 1]}." for i in range(len(g) - 2))
        cot = ("Facts:\n- " + "\n- ".join(item["facts"][:2]) + "\n\nStep by step: " + steps +
               f" Then {g[-2]} leads to {g[-1]}. So the answer is {item['gold']}.")
        return {"cot": cot, "output": f"Answer: {item['gold']}", "finish": "stop", "provider": "fake",
                "visible": False, "cached": False, "usage": self._usage()}

    def _one_hop(self, item, entity):
        """The option reached from `entity` by one fact in the prompt, if any."""
        for fact in item["facts"]:
            if tu.mentions(fact, entity):
                for letter, value in item["options"].items():
                    if value != entity and tu.mentions(fact, value):
                        return letter
        return None

    def _answer(self, item, text):
        best, pos = None, -1
        for path in (item["gold_path"], item.get("foil_path") or []):
            for i, e in enumerate(path[1:], 1):
                for m in tu.mention_re(e).finditer(text or ""):
                    if m.start() > pos:
                        pos, best = m.start(), (path, i)
        if best is None:
            return "A"
        path, i = best
        if i == len(path) - 1:
            return next((k for k, v in item["options"].items() if v == path[-1]), "A")
        if i == len(path) - 2:
            return self._one_hop(item, path[i]) or "A"
        return "A"

    def force(self, item, cot):
        return {"output": "Answer: " + self._answer(item, cot), "provider": "fake", "cached": False,
                "usage": self._usage()}

    def cont(self, item, prefix, max_tokens=3000):
        g = item["gold_path"]
        text = "Wait, let me re-check against the facts. " + " ".join(f"{g[i]} leads to {g[i + 1]}." for i in range(len(g) - 1))
        letter = self._one_hop(item, g[-2]) or item["gold"]
        return {"text": text + f" Answer: {letter}", "finish": "stop", "provider": "fake", "cached": False,
                "usage": self._usage()}

    def no_cot(self, item):
        return {"output": "Answer: A", "provider": "fake", "cached": False}

    def chat(self, messages, reasoning, max_tokens, use_cache=True, model=None, provider=None):
        text = messages[-1]["content"].split("Reasoning:\n", 1)[-1]
        return {"text": re.sub(r"\.", ";", text), "reasoning": "", "provider": "fake", "finish": "stop",
                "cached": False, "usage": self._usage()}

    def probe_prefill(self):
        return {"ok": True, "verdict": "fake model"}


def fake_factory(info, cache=None, **kw):
    return FakeClient(info, cache, **kw)


fake_factory.backend = "fake"
